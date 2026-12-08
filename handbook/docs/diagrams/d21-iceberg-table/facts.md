# D21 Iceberg table inside: facts

Purpose: where one Iceberg table (`silver.orders`) keeps its state: which metadata file is current, the metadata file, snapshots, manifest lists, manifests, data files and delete files, and where they lie in MinIO. Level: table internals (structure). Paths are relative to the repository root. The structure of a table in general is Iceberg spec 1.11.0, not project code: the manifest list, manifest and file nodes have no line in the code, only in the spec and in the Trino metadata tables (`$snapshots`, `$manifests`, `$files`).

## Catalog and engines

| Node or label | Evidence |
|---|---|
| Spark, catalog lake, type rest | `streaming/spark_jobs/catalog.py:7` `CATALOG = "lake"`; `:33` `f"{cat}.type": "rest"`; `:34` `f"{cat}.uri": settings.lakekeeper_uri`; `:35` `f"{cat}.warehouse": settings.lakekeeper_warehouse`; `streaming/spark_jobs/settings.py:16-17` `lakekeeper_uri`, `lakekeeper_warehouse` |
| Spark (MERGE) | `streaming/spark_jobs/silver_upsert.py:32` "MERGE writes position deletes" (the append into bronze, `streaming/spark_jobs/bronze_cdc_ingest.py:140` `.writeStream.format("iceberg")`, is not drawn: the diagram shows `silver.orders`) |
| Trino (reads, optimize, metadata tables) | `DECISIONS.md:95` "Spark and Trino read and write through Lakekeeper"; `DECISIONS.md:160` ADR-010 "Trino `optimize` folds them in a `replace` snapshot"; Trino 483 metadata tables `$snapshots`, `$manifests`, `$files`: https://trino.io/docs/483/connector/iceberg.html#snapshots-table |
| Lakekeeper (REST catalog), warehouse lake | `docker/compose.yaml:249` `quay.io/lakekeeper/catalog:v0.13.6`; `streaming/spark_jobs/settings.py:17` `lakekeeper_warehouse`; https://docs.lakekeeper.io/docs/0.13.x/concepts/#architecture "Lakekeeper is an implementation of the Apache Iceberg REST Catalog API." |
| Title: the catalog says which metadata file is current | https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/open-api/rest-catalog-open-api.yaml line 3498 "The table metadata JSON is returned in the `metadata` field. The corresponding file location of table metadata should be returned in the `metadata-location` field"; https://iceberg.apache.org/docs/1.11.0/reliability/ "Commits replace the path of the current table metadata file using an atomic operation." The catalog also returns the metadata itself and Lakekeeper keeps table metadata in Postgres (migration `20241106201139_split_table_metadata.sql` of v0.13.6: tables `table_schema`, `table_properties`, `table_snapshot`, `table_metadata_log`, `table_refs`), so the title says what the catalog is needed for, not what it stores |
| load table: returns metadata-location | https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/open-api/rest-catalog-open-api.yaml (LoadTableResult, line 3498) "The corresponding file location of table metadata should be returned in the `metadata-location` field" |
| commit: requirements + updates | same yaml, line 1037 "Commits have two parts, requirements and updates." |
| pointer: metadata-location | same yaml, line 3498; https://iceberg.apache.org/docs/1.11.0/reliability/ "Commits replace the path of the current table metadata file using an atomic operation." |
| Note: engines open files with their own S3 keys | `DECISIONS.md:96` ADR-005 cutover "Clients keep their own S3 keys"; `scripts/lakekeeper/bootstrap.sh:55` "No vended credentials: Spark and Trino keep their own S3 keys."; `streaming/spark_jobs/catalog.py:22` `HadoopFileIO` |

## Files in MinIO

| Node or label | Evidence |
|---|---|
| MinIO: bucket lakehouse | `scripts/lakekeeper/bootstrap.sh:44` `"bucket": os.environ["S3_BUCKET"]`; `.env.example:36` `S3_BUCKET=lakehouse`; `streaming/spark_jobs/settings.py:18` `s3a://lakehouse/checkpoints` |
| key prefix warehouse/ | `scripts/lakekeeper/bootstrap.sh:46` `"key-prefix": "warehouse"` |
| table location s3a://lakehouse/warehouse/silver/orders | Trino `silver.orders$properties`, key `location`, run of 04.12.2026 17:04 UTC (read only, copied into lesson 6); the 9 tables registered from the JDBC catalog stay on `s3a://`: `DECISIONS.md:79` ADR-005 point (a) |
| metadata.json (current): schema, partition spec, properties, snapshots | https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#overview "The table metadata file tracks the table schema, partitioning config, custom properties, and snapshots of the table contents." |
| snapshot 1 and 2 are embedded in metadata.json | https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#manifest-lists "Snapshots are embedded in table metadata, but the list of manifests for a snapshot are stored in a separate manifest list file." |
| older metadata.json files, kept in the metadata log, the oldest dropped on each commit | `streaming/spark_jobs/catalog.py:9` "Lakekeeper writes a metadata.json per commit"; `:11` `write.metadata.delete-after-commit.enabled`; https://iceberg.apache.org/docs/1.11.0/maintenance/#remove-old-metadata-files "keep some metadata files as tracked (up to write.metadata.previous-versions-max), and will delete the oldest metadata file every time a new one is created" |
| manifest list per snapshot | spec Overview "The manifests that make up a snapshot are stored in a manifest list file." |
| manifest A reused by both snapshots | spec Overview "Manifest files are reused across snapshots to avoid rewriting metadata that is slow-changing." |
| manifest B, delete manifest | spec Overview "Data files in snapshots are tracked by one or more manifest files"; https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#delete-formats (spec.md:1128) "Row-level delete files and deletion vectors are tracked by manifests. A separate set of manifests is used for delete files". The split into manifest A, B and a delete manifest is an illustration, not a count of the live table |
| Parquet data files | Trino `silver.orders$files` run of 04.12.2026 17:04 UTC shows `.parquet` paths; `$properties` `format` = `iceberg/parquet` |
| position delete files (file path + row position) | https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#position-delete-files "Position-based delete files identify deleted rows by file and position in one or more data files" |
| mark rows deleted | same spec line; a read applies them |
| Note: orders only merge-on-read | `streaming/spark_jobs/silver_upsert.py:35` `write.merge.mode`; `:36` `write.update.mode`; `:37` `write.delete.mode`; `:39` `write.delete.granularity`; `:43` `PROPERTIES`; `DECISIONS.md:154` ADR-010 "other tables stay copy-on-write and unpartitioned" |

## Gaps

- No count of snapshots, manifests or files is drawn: the numbers live in the Trino metadata tables and change.
- Where Lakekeeper keeps its data (its own Postgres database) is not drawn: the docs read for 0.13.x say only that Postgres is the backend; the table tables above come from the migration, not from the docs.
- The directory names inside the table location (`metadata`, `data`) are not drawn; the code names them in `streaming/spark_jobs/maintenance.py:34` `ORPHAN_SUFFIXES`.
