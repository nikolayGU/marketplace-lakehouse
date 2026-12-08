# Эксплуатация { #operations }

Входная страница по эксплуатации: рабочий документ это `OPERATIONS.md`, пошаговые действия описаны в runbook. Эта страница только ссылается: своего текста, кроме списков, в ней нет. Читатель: инженеры платформы и дежурные.

- [Дежурство: сработал алерт](on-call.md): 13 алертов с серьёзностью и первым шагом, логи, дозаливка данных, действия, которые нужно согласовать
- [OPERATIONS](../../../OPERATIONS.md): профили, порты, ежедневные команды, задания, наблюдаемость, обслуживание, резервное копирование
- [Алерты](../reference/alerts.md): генерируются из правил Prometheus, 16 правил и 13 имён, у каждого ссылка на runbook; доставки нет, алерты читают в интерфейсе Prometheus (ADR-023)
- [Сценарии отказов](../../../docs/failure-scenarios.md): одиннадцать описанных сценариев, десять chaos-скриптов и их проверки
- [Отказ и восстановление (D14)](../architecture/runtime.md#failure-and-recovery): схема 4 из 11 сценариев (1, 6, 7, 10b)
- [Evidence](../../../docs/evidence.md): измерения и статус
- [OPERATIONS, Backup](../../../OPERATIONS.md#backup): регулярной копии нет, что теряет пересборка, где хранится копия `.env`

## Runbook { #runbooks }

- [airflow-dag-failed](../../../docs/runbooks/airflow-dag-failed.md)
- [connector-failed](../../../docs/runbooks/connector-failed.md)
- [containers](../../../docs/runbooks/containers.md)
- [disk-full](../../../docs/runbooks/disk-full.md)
- [dq-checks](../../../docs/runbooks/dq-checks.md)
- [freshness](../../../docs/runbooks/freshness.md)
- [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md)
- [spark-stalled](../../../docs/runbooks/spark-stalled.md)

## Источники { #sources }

- [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)
- [OPERATIONS, Runbooks](../../../OPERATIONS.md#runbooks)
