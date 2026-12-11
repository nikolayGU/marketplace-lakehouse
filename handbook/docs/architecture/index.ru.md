# Архитектура (arc42) { #architecture-arc42 }

Карта глав архитектуры платформы по шаблону arc42. Каждая глава это короткая страница, которая объясняет и ссылается: факты остаются в документах репозитория из раздела «Источники». Аудитория: инженеры данных и платформы, все, кому нужно увидеть, как система устроена целиком. Глава 12 (глоссарий) лежит в разделе «С чего начать»: [глоссарий](../start/glossary.md), чтобы новичок встретил её первой.

| Глава arc42 | Страница | Основные источники | Схема |
|---|---|---|---|
| 1 Цели, 2 Ограничения | [Goals and constraints](goals-constraints.md) | README, ARCHITECTURE, ADR-029 | нет |
| 3 Контекст и границы | [Context and scope](context.md) | README, ADR-001 | D01 контекст, D12 процесс заказа, D13 состояния заказа |
| 4 Стратегия решения | [Solution strategy](strategy.md) | DECISIONS | нет |
| 5 Строительные блоки | [Building blocks](building-blocks.md) | ARCHITECTURE, compose | D02 контейнеры, D03 компоненты |
| 6 Выполнение | [Runtime](runtime.md) | ADR-007, 021, 022, сценарии отказов | D10 последовательность, D11 активность, D14 отказы |
| 7 Развёртывание | [Deployment](deployment.md) | OPERATIONS | D04 развёртывание |
| 8 Сквозные концепции | [Cross-cutting concepts](concepts.md) | ARCHITECTURE, контракты | нет |
| 9 Решения | [Decisions](decisions.md) | DECISIONS | нет |
| 10 Качество | [Quality](quality.md) | OPERATIONS, evidence | нет |
| 11 Риски и ограничения | [Risks and limits](risks.md) | ARCHITECTURE, README, evidence | нет |

## Метки статуса { #status-labels }

Утверждения о надёжности и скорости несут одну из четырёх меток, у каждой есть ссылка на подтверждение, тест или код:

- **Implemented**: код есть.
- **Verified**: тест или проверка в репозитории это покрывает.
- **Measured**: числа живого прогона с датой.
- **Not proven**: не запускалось вживую или не построено, причина указана.

Источник меток: [evidence](../../../docs/evidence.md) («Status» и «Not proven yet»). «Effectively-once» всегда означает конечное состояние silver, равное источнику, а не сквозную транзакционную гарантию ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

## Источники { #sources }

- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [DECISIONS](../../../DECISIONS.md)
- [OPERATIONS](../../../OPERATIONS.md)
- [README](../../../README.md)
- [evidence](../../../docs/evidence.md)
