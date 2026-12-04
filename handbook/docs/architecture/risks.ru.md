# Риски и ограничения { #risks-and-limits }

Глава 11 arc42: разрыв с продакшеном, что ещё не доказано и ограничения учебного проекта. Аудитория: интервьюеры и инженеры платформы.

Страница показывает ограничения как есть. Ничего не смягчено: если утверждение не доказано, так и сказано.

## Разрыв с продакшеном { #production-gap }

Проект запускает один экземпляр каждого сервиса на одном ноутбуке. Восемь измерений, где продакшен отличается: высокая доступность, масштаб, безопасность, управление данными, окружения и деплой, наблюдаемость и дежурства, резервное копирование и восстановление после сбоя, стоимость. По каждому таблица в [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap) называет, что есть в проекте, чего не хватает, замену на ноутбуке и что используют в продакшене. Таблица остаётся там, здесь она не копируется.

Что сознательно отсутствует и почему: [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent).

## Ещё не доказано { #not-proven-yet }

Метка: **Not proven** для каждого пункта. Источник это список в [evidence](../../../docs/evidence.md#not-proven-yet):

- Потеря checkpoint silver вживую. Её покрывает юнит-тест ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)); живой прогон не делали, потому что он переписал бы строки без LSN ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).
- Прогон без присмотра в течение 24 часов: не запускался, отменён 2026-11-04.
- Смена схемы в источнике вживую: не делалась ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)); её покрывают юнит-тесты Spark ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).
- `iceberg_orphans` по недельному расписанию: приостановлен, потому что `remove_orphan_files` удаляет файлы, а у lake нет регулярной резервной копии ([OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance), [ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy)).
- `rewrite-position-deletes` на `silver.orders`: упал 2026-10-23 и с тех пор вживую не запускался ([OPERATIONS, Not proven yet](../../../OPERATIONS.md#not-proven-yet)).
- Сценарий хаоса 10, частичная обработка при нехватке памяти Trino: не делался, необязательный ([evidence, Status](../../../docs/evidence.md#status)).
- Сценарий 8 вживую против алерта `CdcStalledSourceWrites` (сценарий короче окна алерта) и `SparkRestartLoop` как живое срабатывание: не показаны ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).
- Старт Grafana без сети с новым томом `grafana`: не доказан ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).
- Аутентификация Trino: не сделана. Имя пользователя это только метка ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control)).

Каждый пункт списка evidence назван выше. Есть ещё два списка: [OPERATIONS, Not proven yet](../../../OPERATIONS.md#not-proven-yet) и абзац «Not proven live» в [OPERATIONS, Backup](../../../OPERATIONS.md#backup) (MinIO или Lakekeeper недоступны, пока задача пишет, переполненный диск, восстановление из копии).

## Цели восстановления не определены { #recovery-objectives-are-not-defined }

RPO и RTO не определены. Регулярной резервной копии нет, и восстановление из копии ни разу не отрабатывали. Процедура восстановления для локального стенда это пересборка (`make nuke && make bootstrap`), и при пересборке теряются в том числе позиция реплея, история Airflow, состояние Grafana вне provisioning и весь CDC, ещё лежащий в Kafka (хранение 24 ч). Таблица по состояниям: [OPERATIONS, Backup](../../../OPERATIONS.md#backup); README называет тот же пробел «Restore from a backup: not done» ([README, Limits and security](../../../README.md#limits-and-security)).

## Ограничения дизайна, которые могут дать неверное или устаревшее значение { #design-limits-that-can-produce-a-wrong-or-stale-value }

- **Упорядочивание по LSN** надёжно только при одном писателе на ключ. У источника здесь он один, реплеер. При нескольких писателях повторная вставка могла бы оставить удалённую строку удалённой; позиция коммита, которая это исправляет, уже хранится в bronze, но silver её не использует ([ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table), [ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)).
- **Хранение Kafka** 24 ч или 2 GiB на партицию, один брокер и нет переключения при отказе. Потребителю, который простоял дольше, нужен инкрементальный снимок, он восстанавливает ключи, которых в silver нет; ключи, которые silver уже хранит с LSN из потока, остаются устаревшими до их следующего изменения ([ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker), [ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)).
- **Снимки bronze никогда не удаляются**, потому что чтение silver не переживёт удаления своего первого снимка, а каждый прогон обходит все сохранённые снимки, поэтому за временем прогона нужно следить ([ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)).
- **Gold** может на миг не показать дату между двумя коммитами `delete+insert`, а мягко удалённый заказ или продавец, перешедший в другой штат, оставляют свои старые даты устаревшими до `--full-refresh` ([ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)).
- **Задержка silver** это минуты по замыслу, не секунды. Метка: **Implemented**, расписание раз в 5 минут в [`airflow/dags/silver_upsert.py`](../../../airflow/dags/silver_upsert.py) ([ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)).

## Ограничения безопасности { #security-limits }

Локальный стенд, а не укреплённая система: порты на loopback, у большинства сервисов нет входа, общие учётные записи, root в двух контейнерах, сокет Docker, смонтированный в двух сервисах, и образы без сканирования на CVE. Список в [README, Security model](../../../README.md#security-model), решение в [ADR-029](../../../DECISIONS.md#adr-029-local-security-model). Модели угроз нет; ADR-029 говорит, что принимает локальная модель.

## Источники { #sources }

- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [README, Limits and security](../../../README.md#limits-and-security)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
- [evidence, Status](../../../docs/evidence.md#status)
- [OPERATIONS, Backup](../../../OPERATIONS.md#backup)
- [DECISIONS, ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
- [DECISIONS, ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)
- [DECISIONS, ADR-029](../../../DECISIONS.md#adr-029-local-security-model)
- [OPERATIONS, Not proven yet](../../../OPERATIONS.md#not-proven-yet)
