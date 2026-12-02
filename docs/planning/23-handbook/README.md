# Пакет 23: справочник проекта (handbook)

Документация и визуальная модель Marketplace Lakehouse по ТЗ владельца от 26.11.2026. Ветка
`study/handbook`: коммиты можно, слияние в `main` и push нельзя без отдельного «ок».

Этап 1 (аудит, план, прототипы) закрыт, если владелец принял прототипы и план. Дальше каждый этап
по своему «ок».

Пересмотр 02.12 по решению владельца, две цели: (1) рабочая база знаний, по которой
дата-департамент читает и правит платформу; (2) изучение Kafka, CDC, Iceberg и Spark. Что это
поменяло: `implementation-plan.md`, раздел «Пересмотр 02.12».

| Документ | Что |
|---|---|
| [documentation-audit.md](documentation-audit.md) | что есть, что устарело, дубли, пробелы, статусы утверждений |
| [audience-matrix.md](audience-matrix.md) | роли, задачи, вопросы, маршруты |
| [documentation-architecture.md](documentation-architecture.md) | портал, языки, источники истины, сборка |
| [diagram-plan.md](diagram-plan.md) | каталог схем, нотации, приоритеты |
| [tooling-evaluation.md](tooling-evaluation.md) | выбранные инструменты, замеры, отказы |
| [implementation-plan.md](implementation-plan.md) | этапы 2-7, файлы, проверки, риски, решения владельца |
| [acceptance-criteria.md](acceptance-criteria.md) | проверяемые критерии |
| [measurements.md](measurements.md) | команды и вывод замеров инструментов |

Прототипы: [handbook/docs/prototypes.md](../../../handbook/docs/prototypes.md), исходники в
`handbook/docs/diagrams/prototypes/`. Как открыть сайт и схемы: [handbook/README.md](../../../handbook/README.md).
