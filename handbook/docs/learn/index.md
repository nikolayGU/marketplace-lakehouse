# Учебный маршрут

Десять уроков с одним сквозным сюжетом: один заказ проходит всю платформу, от строки в PostgreSQL до графика в Superset. Читатель: ученик, который хочет понять и объяснить каждое решение. Уроки идут по порядку.

Каждый урок будет устроен одинаково: цель и что нужно знать заранее; что происходит и почему так; схема; команды только на чтение (`make verify-fast`, `make reconcile`, `select` в Trino, `make kafka-topics`, просмотр DAG без запуска); ожидаемый результат и самопроверка; 3-5 вопросов; ссылки в справочник и в вопросы [interview notes](../../../docs/interview-notes.md).

## План

1. Что за платформа и как её безопасно запустить и смотреть.
2. Как найти и прочитать витрину gold (GMV по дням).
3. Откуда берётся заказ в Postgres: реплей Olist, сдвиг дат.
4. WAL, слот и Debezium: как изменение становится событием.
5. Kafka и bronze: ключ, offset, micro-batch, checkpoint, журнал с повторами.
6. Silver: MERGE по ключу и старшему LSN, мягкие удаления, quarantine.
7. Как проверяется правильность: verify, reconcile, fingerprints, dq_checks.
8. dbt на Trino: staging, intermediate, marts, тесты; BI только на чтение.
9. Airflow: расписания, Assets, пулы, где смотреть состояние.
10. Отказ и восстановление: разбор одного сценария по [failure scenarios](../../../docs/failure-scenarios.md), без запуска chaos.

Упражнения, которые меняют данные (chaos, реплей, `make silver`), в уроках только описаны: условия, последствия, отдельный ручной запуск после явного согласования.

## Sources

- [README](../../../README.md)
- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [OPERATIONS](../../../OPERATIONS.md)
- [DECISIONS](../../../DECISIONS.md)
- [evidence](../../../docs/evidence.md)
- [interview notes](../../../docs/interview-notes.md)
- [failure scenarios](../../../docs/failure-scenarios.md)

Страницы уроков: запланировано.
