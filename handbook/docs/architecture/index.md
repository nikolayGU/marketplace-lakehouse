# Architecture (arc42)

Map of the architecture chapters of the platform, following the arc42 template. Each chapter is a short page that explains and links; facts stay in the repository documents listed under Sources. Audience: data and platform engineers, anyone who needs to see how the system fits together. Chapter 12 (Glossary) lives in [Start Here](../start/glossary.md) so that a learner meets it first.

| arc42 chapter | Page | Main sources | Diagram |
|---|---|---|---|
| 1 Goals, 2 Constraints | [Goals and constraints](goals-constraints.md) | README, ARCHITECTURE, ADR-029 | none |
| 3 Context and scope | [Context and scope](context.md) | README, ADR-001 | D01 context, D12 order process, D13 order states |
| 4 Solution strategy | [Solution strategy](strategy.md) | DECISIONS | none |
| 5 Building blocks | [Building blocks](building-blocks.md) | ARCHITECTURE, compose | D02 containers, D03 components |
| 6 Runtime | [Runtime](runtime.md) | ADR-007, 021, 022, failure scenarios | D10 sequence, D11 activity, D14 failures |
| 7 Deployment | [Deployment](deployment.md) | OPERATIONS | D04 deployment |
| 8 Cross-cutting concepts | [Cross-cutting concepts](concepts.md) | ARCHITECTURE, contracts | none |
| 9 Decisions | [Decisions](decisions.md) | DECISIONS | none |
| 10 Quality | [Quality](quality.md) | OPERATIONS, evidence | none |
| 11 Risks and limits | [Risks and limits](risks.md) | ARCHITECTURE, README, evidence | none |

## Status labels

Statements about reliability and speed carry one of four labels, each with a link to its evidence, test or code:

- **Implemented**: the code exists.
- **Verified**: a test or check in the repository covers it.
- **Measured**: numbers from a live run, with the date.
- **Not proven**: not run live, or not built; the reason is given.

The source of the labels is [evidence](../../../docs/evidence.md) ("Status" and "Not proven yet"). "Effectively-once" always means the final state of silver equal to the source, never an end-to-end transactional guarantee ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

## Sources

- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [DECISIONS](../../../DECISIONS.md)
- [OPERATIONS](../../../OPERATIONS.md)
- [README](../../../README.md)
- [evidence](../../../docs/evidence.md)
