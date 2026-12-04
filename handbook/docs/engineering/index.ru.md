# Справочник по инженерии { #engineering-reference }

Входная страница справочника по инженерии: DAG, команды make, порты и профили, тесты. Большинство страниц генерируется из файлов репозитория при сборке. Читатель: инженеры, которые дорабатывают или запускают стенд.

- [DAG и задания](dags.md): файлы DAG из `airflow/dags`, генерируется
- [Команды make](make-commands.md): цели Makefile, генерируется
- [Порты и профили](ports-profiles.md): сервисы `docker/compose.yaml`, генерируется
- [Алерты](../reference/alerts.md): генерируются из правил Prometheus
- [Тесты и проверки](tests.md): каждая проверка с командой, местом запуска, записью данных и состоянием подтверждения

## Источники { #sources }

- [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)
- [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)
