# Facts behind the Component diagram (d03)

Purpose: the modules and functions inside the two Spark jobs, `spark-bronze` (bronze_cdc_ingest) and `spark-silver` (silver_upsert), and what each talks to. Level: C4 Component (L3). A component here is a module or a function that exists in the code. Paths are relative to the repository root.

## Containers, components and shared modules

| Node or label | file:line | Quote |
|---|---|---|
| spark-bronze, Spark Structured Streaming, profile core, long-running | `docker/compose.yaml:302`, `:311`, `:319` | `spark-bronze:`; `profiles: [core]`; `command: ["bronze_cdc_ingest"]   # run-job.sh spark-submits spark_jobs/<name>.py` |
| 20 s micro-batch | `streaming/spark_jobs/settings.py:25`; `streaming/spark_jobs/bronze_cdc_ingest.py:143` | `bronze_trigger_seconds: int = 20`; `.trigger(processingTime=f"{settings.bronze_trigger_seconds} seconds")` |
| spark-silver, container of the same image, Spark Trigger.AvailableNow, Airflow starts it as lakehouse-silver-merge, make silver by hand (profile jobs), exits when done | `airflow/dags/silver_upsert.py:54`; `airflow/dags/lakehouse/spark_task.py:17`, `:21`; `docker/compose.yaml:397`, `:401`, `:409`, `:415`; `streaming/spark_jobs/silver_upsert.py:325` | `spark-silver:`; `profiles: [jobs]`; `command: ["silver_upsert"]`; `restart: "no"`; `.trigger(availableNow=True)` |
| started by the Airflow task merge | `airflow/dags/silver_upsert.py:52-57` | `merge = DockerOperator(` ... `command=["silver_upsert"]` |
| bronze_cdc_ingest.main: readStream (Kafka) to writeStream (Iceberg), trigger 20 s, startingOffsets earliest, failOnDataLoss true | `streaming/spark_jobs/bronze_cdc_ingest.py:117`, `:126-136`, `:138-148` | `def main() -> None:`; `.option("startingOffsets", "earliest")`; `.option("failOnDataLoss", "true")`; `.writeStream.format("iceberg")` |
| subscribePattern oltp.shop.* | `streaming/spark_jobs/bronze_cdc_ingest.py:129`; `streaming/spark_jobs/settings.py:24` | `.option("subscribePattern", settings.bronze_topic_pattern)`; `bronze_topic_pattern: str = r"oltp\.shop\..*"` |
| to_bronze, ENVELOPE: Kafka record to bronze row; before and after stay JSON text; raw kept when op is null | `streaming/spark_jobs/bronze_cdc_ingest.py:26`, `:92-114`, `:4`, `:112` | `ENVELOPE = StructType(`; `def to_bronze(kafka: DataFrame) -> DataFrame:`; "keeps `before` and `after` as JSON text"; `F.when(env["op"].isNull(), value).alias("raw")` |
| ensure_table (bronze): create table if not exists, adds missing columns | `streaming/spark_jobs/bronze_cdc_ingest.py:74-83`, `:46` | `def ensure_table(spark: SparkSession) -> None:`; `create table if not exists {TABLE} (`; `alter table {TABLE} add column` |
| ensure_table is called at start | `streaming/spark_jobs/bronze_cdc_ingest.py:124` | `ensure_table(spark)` |
| metrics.start_metrics, PrometheusListener, :4041, Kafka lag, last batch time | `streaming/spark_jobs/bronze_cdc_ingest.py:121`; `streaming/spark_jobs/metrics.py:47`, `:92`; `docker/compose.yaml:326` | `spark.streams.addListener(start_metrics(settings.metrics_port))`; `class PrometheusListener(StreamingQueryListener):`; `def start_metrics(port: int)`; `METRICS_PORT: "4041"` |
| silver_upsert.main, run: readStream (Iceberg bronze), foreachBatch, availableNow, checkpoint silver_upsert | `streaming/spark_jobs/silver_upsert.py:304-329`, `:332-344` | `def run(`; `spark.readStream.format("iceberg")`; `.foreachBatch(lambda batch, batch_id: merge_batch(batch, batch_id, contracts))`; `f"{settings.checkpoint_root}/{QUERY_NAME}"` |
| ensure_table, converge_layout (silver): tables from contracts; fails on a column mismatch | `streaming/spark_jobs/silver_upsert.py:176`, `:192-214`, `:314-315` | `def converge_layout(`; `def ensure_table(`; `raise RuntimeError(` "does not match contracts/silver/..."; `ensure_table(spark, contract)` in `run` |
| merge_batch: groups the batch by source_table | `streaming/spark_jobs/silver_upsert.py:284-301` | `def merge_batch(`; `batch.groupBy("source_table").count().collect()` |
| merge_table: one table of the batch, reject, dedup, merge | `streaming/spark_jobs/silver_upsert.py:246-281` | `def merge_table(events, count, batch_id, contract)`; calls `quarantine(...)`, `latest_per_key(...)`, `merge_sql(...)` |
| row_images, reason: typed columns and the rejection reason | `streaming/spark_jobs/silver_upsert.py:80-101`, `:104-122` | "`_reason`, null when the event can become a silver row"; reasons `unparsed_envelope`, `unknown_op`, `null_key`, `type_mismatch`, `null_required` |
| latest_per_key: newest event per key: lsn, ts_ms, kafka_offset | `streaming/spark_jobs/silver_upsert.py:132-150` | `F.col("_last_lsn").desc_nulls_last(), F.col("ts_ms").desc_nulls_last(), F.col("kafka_offset").desc()` |
| merge_sql: MERGE INTO with the _last_lsn guard | `streaming/spark_jobs/silver_upsert.py:153-167` | `newer = "(t._last_lsn is null or s._last_lsn > t._last_lsn)"`; `merge into {target} t` |
| quarantine, quarantine_rows: MERGE on topic, partition, offset | `streaming/spark_jobs/silver_upsert.py:217-243` | "Keyed by Kafka coordinates, so a replayed batch finds its events already there."; `when not matched then insert *` |
| edge merge_batch to quarantine, no_contract | `streaming/spark_jobs/silver_upsert.py:292-298` | `quarantine_rows(events, F.lit("no_contract"), payload, batch_id)` |
| edge merge_table to quarantine, rejected events | `streaming/spark_jobs/silver_upsert.py:249-253` | `rejected = images.where(F.col("_reason").isNotNull())`; `quarantine(quarantine_rows(rejected, ...))` |
| catalog.build_session: Iceberg catalog lake (REST), S3A pointed at MinIO | `streaming/spark_jobs/catalog.py:14-37`, `:40-46` (type rest at `:33`, endpoint at `:26`) | `f"{cat}.type": "rest"`; `"spark.hadoop.fs.s3a.endpoint": settings.s3_endpoint`; `def build_session(app_name, settings)` |
| both jobs call build_session | `streaming/spark_jobs/bronze_cdc_ingest.py:120`; `streaming/spark_jobs/silver_upsert.py:336` | `spark = build_session(QUERY_NAME, settings)` |
| contracts.load_contracts: JSON Schema to wire schema and silver casts | `streaming/spark_jobs/contracts.py:1-6`, `:99-107`; `streaming/spark_jobs/silver_upsert.py:335` | "`type` is the JSON type Debezium writes into before/after, `x-silver-type` is the column type in silver"; `contracts = load_contracts(Path(settings.contracts_dir))` |
| contracts/silver/*.json, 7 JSON Schemas in the image | `streaming/Dockerfile:36`; `streaming/spark_jobs/settings.py:30`; `airflow/dags/lakehouse/settings.py:30-40` | `COPY --from=contracts silver/ /opt/app/contracts/silver/`; `contracts_dir: str = "/opt/app/contracts/silver"`; seven source tables in `SILVER_KEYS` |
| offsets.kafka_lag: latest minus end offset per partition | `streaming/spark_jobs/offsets.py:29`; `streaming/spark_jobs/metrics.py:15`, `:78` | `def kafka_lag(end_offset, latest_offset)`; `from spark_jobs.offsets import kafka_lag`; `for (topic, partition), lag in kafka_lag(source.endOffset, source.latestOffset).items()` |
| settings.Settings: environment variables of both jobs | `streaming/spark_jobs/settings.py:1`, `:11`; `bronze_cdc_ingest.py:119`; `silver_upsert.py:334` | "Every value arrives from compose as an environment variable."; `settings = Settings()` |
| airflow DAG silver_upsert, task merge, DockerOperator, pool lake_writers, every 5 min | `airflow/dags/silver_upsert.py:30`, `:52-58`; `airflow/dags/lakehouse/spark_task.py:25` | `schedule="*/5 * * * *"`; `DockerOperator(task_id="merge", ... **spark_job_kwargs(LAKE_WRITERS_POOL))`; `"pool": pool` |
| kafka, topics oltp.shop.* | `ARCHITECTURE.md:75-78` | "one topic per table, `oltp.shop.<table>`"; "subscribes to `oltp.shop.*`" |
| lakekeeper, Iceberg REST catalog | `streaming/spark_jobs/catalog.py:33-34`; `streaming/spark_jobs/settings.py:16` | `f"{cat}.type": "rest"`; `lakekeeper_uri: str = "http://lakekeeper:8181/catalog"` |
| minio, warehouse/ and checkpoints/ | `streaming/spark_jobs/settings.py:18`; `streaming/README.md:12` | `checkpoint_root: str = "s3a://lakehouse/checkpoints"`; "checkpoint `s3a://lakehouse/checkpoints/bronze_cdc_ingest`" |
| checkpoint bronze_cdc_ingest, checkpoint silver_upsert | `streaming/spark_jobs/bronze_cdc_ingest.py:144`; `streaming/spark_jobs/silver_upsert.py:341` | `.option("checkpointLocation", f"{settings.checkpoint_root}/{QUERY_NAME}")`; `f"{settings.checkpoint_root}/{QUERY_NAME}"` |
| prometheus, scrape spark-bronze:4041, /metrics | `observability/prometheus/prometheus.yml:15` | `- targets: ["spark-bronze:4041"]` |
| Iceberg tables: bronze.cdc_events, append-only journal | `streaming/spark_jobs/bronze_cdc_ingest.py:18`, `:142`; `ARCHITECTURE.md:79-81` | `TABLE = f"{CATALOG}.bronze.cdc_events"`; `.outputMode("append")` |
| silver.* (7 tables), typed, soft deletes | `streaming/spark_jobs/silver_upsert.py:25`, `:7`; `airflow/dags/lakehouse/settings.py:30-40` | `SILVER = f"{CATALOG}.silver"`; "Deletes are soft (`_is_deleted`, ADR-009...)" |
| silver.quarantine, one row per Kafka record | `streaming/spark_jobs/silver_upsert.py:26`, `:8`; `DECISIONS.md:298` ADR-021 | `QUARANTINE = f"{SILVER}.quarantine"`; "`silver.quarantine` with a reason, once per Kafka record" |
| Iceberg append from bronze job; data files in MinIO | `streaming/spark_jobs/catalog.py:22`, `:26`; `ARCHITECTURE.md:79-81` | `HadoopFileIO` with S3A at `settings.s3_endpoint`; "appends raw envelopes to `bronze.cdc_events` (Iceberg)" |
| snapshots after the checkpoint (silver reads bronze incrementally) | `streaming/spark_jobs/silver_upsert.py:3`, `:317-321`; `DECISIONS.md:108` ADR-007 | "reads every bronze snapshot committed since the last run, then exits"; `.load(BRONZE)` |
| Legend: solid line is data flow, dashed amber is call, catalog or start, dotted is telemetry, red is the quarantine path | diagram convention shared with `d02-containers` | the same classes `flow`, `control`, `telemetry`, `rejectflow` as d02 and d05 |

## Gaps

- `progress.py` (`watermark_seconds`, `state_totals`) is not drawn: `PrometheusListener` calls it only for queries with stateful operators (`streaming/spark_jobs/metrics.py:69-76`), and neither bronze nor silver has any. It serves `orders_per_minute`, which is outside this diagram.
- `silver_upsert.py` does not import `metrics` (grep of the file finds no `metrics` import), so `spark-silver` exposes no Prometheus endpoint and has no listener. Its Spark UI port 4042 is declared in compose (`docker/compose.yaml:414`); whether it is published in an Airflow run is not verified (see the same gap in d04).
- The edge "each micro-batch" from `main` to `to_bronze` is the function call that `main` builds into the streaming query (`bronze_cdc_ingest.py:139`); Spark runs it per micro-batch. Per-batch execution is Spark behaviour, not stated in the repo.
- Kafka is drawn once; the actual source is the 7 topics `oltp.shop.<table>`.
- Lakekeeper is drawn as the catalog endpoint only. It stores metadata in postgres-meta (shown in d02), and the file I/O goes straight from Spark to MinIO (`HadoopFileIO`, `catalog.py:22`).
- `silver.orders_per_minute` (written by the stateful job, ADR-024) is not part of the 7 silver tables of `silver_upsert` and is not drawn.
- `maintenance.py`, `iceberg_demo.py` and `orders_per_minute.py` in `streaming/spark_jobs/` are not components of these two jobs.
- The Airflow side (short-circuit task, Variable, Asset) is in d11, not here.

## Render

`handbook/build.sh` draws `enterprise.svg` from `enterprise.d2` (d2 v0.9.0, `handbook/tools/versions.txt`) and a dark PNG from `dark.d2` into `handbook/.cache/media`; no `dark.svg`. The same command by hand, from this folder: `d2 enterprise.d2 enterprise.svg`.
