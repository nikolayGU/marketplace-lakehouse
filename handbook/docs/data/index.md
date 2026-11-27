# Data Reference

Entry page for the data reference: structure of silver, columns, business metrics, contracts and lineage. Audience: analysts and data engineers.

- [ERD](erd.md): silver tables and keys; the seven silver tables mirror the seven source tables plus technical columns (see `contracts/` and `oltp/migrations/001_schema.sql`)
- [Column dictionary](../reference/columns.md): generated from contracts and dbt files
- [Business metrics](metrics.md): GMV, AOV and the other definitions
- [Data contracts](../reference/contracts.md): generated from `contracts/*.json`
- [Lineage](lineage.md): table flow, column example for GMV
- dbt docs site: planned

## Sources

- [dbt/README.md](../../../dbt/README.md)
- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [contracts/README.md](../../../contracts/README.md)
- [README, Data](../../../README.md#data)

Content: planned.
