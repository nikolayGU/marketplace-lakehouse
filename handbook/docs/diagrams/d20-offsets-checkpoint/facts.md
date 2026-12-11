# D20 Offsets and checkpoint: facts

Purpose: who remembers which position on the path from the `oltp.shop.orders` topic to bronze: Kafka, Kafka Connect, Spark. Level: state and positions (bronze side). Paths are relative to the repository root.

## Nodes

| Diagram label | Evidence |
|---|---|
| PostgreSQL, WAL, slot shop_slot | `connect/shop-connector.json:14` `"slot.name": "shop_slot"`; `docker/compose.yaml:62` `wal_level=logical` |
| Kafka Connect worker, connector shop-connector, 1 task | `connect/shop-connector.json:4` `io.debezium.connector.postgresql.PostgresConnector`; `Makefile:119` `curl -s http://127.0.0.1:8083/connectors/shop-connector/status`; one task on the stand: `make connector-status` output of 04.12.2026 17:04 UTC (`tasks` holds id 0 only; the output is printed in lesson 4, `handbook/docs/learn/04-kafka.md`, section «Команды на чтение») |
| topic connect-offsets | `docker/compose.yaml:138` `OFFSET_STORAGE_TOPIC: connect-offsets`; general: Kafka Connect 4.2 user guide, https://kafka.apache.org/42/kafka-connect/user-guide/#running-kafka-connect, "offset.storage.topic - Name for the topic to use for storing offsets" |
| flushed every 60 s by default | https://kafka.apache.org/42/configuration/kafka-connect-configs/#connectconfigs_offset.flush.interval.ms, "Interval at which to try committing offsets for tasks.", default "60000 (1 minute)"; `offset.flush.interval.ms` is not set in `docker/compose.yaml`, `connect/` and `.env.example` (`grep -rn offset.flush.interval.ms docker connect .env.example` is empty on 04.12.2026); `docs/failure-scenarios.md:117` "Connect stores source offsets every 60 s (`offset.flush.interval.ms`)" |
| so a hard stop re-sends events | `docs/failure-scenarios.md:117-120` "every event emitted after the stored offset is sent a second time with the same LSN"; `DECISIONS.md:122-124` |
| topic oltp.shop.orders, 3 partitions, replication factor 1, retention 24 h or 2 GiB per partition | `DECISIONS.md:56-57` "one broker, RF 1, 3 partitions per topic. Retention is 24 h or 2 GiB per partition, whichever comes first"; `docker/compose.yaml:103` `KAFKA_LOG_RETENTION_BYTES: 2147483648`; `connect/register.sh:36` `kafka-topics.sh`, `:38` `--replication-factor 1`; stand output of `make kafka-topics`, 04.12.2026 17:04 UTC (`PartitionCount: 3 ReplicationFactor: 1 ... retention.ms=86400000,retention.bytes=2147483648`) |
| partition p, offset 0, 1, 2, order inside the partition | https://kafka.apache.org/43/getting-started/introduction/#main-concepts-and-terminology, "any consumer of a given topic-partition will always read that partition's events in exactly the same order as they were written"; https://kafka.apache.org/43/design/design/#consumer-position, "the offset of the next message to consume" |
| Key = primary key of the row | `ARCHITECTURE.md:77-78` "keyed by primary key, 3 partitions" |
| hash(key) picks the partition | https://kafka.apache.org/43/design/design/#load-balancing, "specify a key to partition by and using this to hash to a partition" |
| More partitions would move keys | https://kafka.apache.org/43/operations/basic-kafka-operations/#modifying-topics, "the default partitioner's mapping logic changes when the partition count increases" |
| spark-bronze, bronze_cdc_ingest, readStream, subscribePattern oltp.shop.* | `streaming/spark_jobs/bronze_cdc_ingest.py:127` `readStream`; `:129` `subscribePattern`; `streaming/spark_jobs/settings.py:24` `bronze_topic_pattern` `oltp\.shop\..*`; `streaming/spark_jobs/bronze_cdc_ingest.py:19` `QUERY_NAME = "bronze_cdc_ingest"` |
| Spark checkpoint s3a://lakehouse/checkpoints/bronze_cdc_ingest | `streaming/spark_jobs/settings.py:18` `checkpoint_root`; `streaming/spark_jobs/bronze_cdc_ingest.py:144` `checkpointLocation`; `OPERATIONS.md:191` "checkpoint at `s3a://lakehouse/checkpoints/bronze_cdc_ingest`". The bucket content was not listed (not checked) |
| ranges of offsets per micro-batch; resume point | https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#recovering-from-failures-with-checkpointing, "the query will save all the progress information (i.e. range of offsets processed in each trigger)"; `streaming/spark_jobs/bronze_cdc_ingest.py:130` "afterwards offsets come from the checkpoint" |
| Consumer groups: kafka-consumer-groups shows no group for Spark (Spark commits no offset to a group) | https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#kafka-specific-configurations, "enable.auto.commit: Kafka source doesn't commit any offset."; `Makefile:93` `kafka-consumer-groups.sh ... --all-groups --describe` |
| (label above) no group for Spark in the tool | stand output of `make kafka-groups` and `kafka-consumer-groups.sh --list`, 04.12.2026 17:04 UTC: no rows. Spark: [Kafka source configuration](https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#kafka-specific-configurations), "group.id: Kafka source will create a unique group id for each query automatically"; [offset fetching](https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#offset-fetching), the driver fetches offsets through AdminClient. Read-only check `kafka-groups.sh --list`, 04.12.2026 17:27 UTC: one group, `connect-lakehouse`, type `Classic`, protocol `connect`, no Spark group; `kafka-consumer-groups.sh --describe --group connect-lakehouse` answers "is not a consumer group (connect)". Why the type is named so is not explained by the Kafka 4.3 operations page: not verified. `docker/compose.yaml:136` `GROUP_ID` |
| Legend: Topic kept by Connect | the topic connect-offsets row above (`docker/compose.yaml:138`) |
| Iceberg bronze.cdc_events, kafka_partition and kafka_offset in every row | `streaming/spark_jobs/bronze_cdc_ingest.py:18` `TABLE`; `:48-49` DDL `kafka_partition`, `kafka_offset`; `:99-100` `.alias("kafka_partition")`, `.alias("kafka_offset")` |
| bronze_offsets_ok: per topic partition, no offset twice, no gap | `scripts/chaos/lib.sh:234` `bronze_offsets_ok`; `:236-240` `group by topic, kafka_partition having count(*) > count(distinct kafka_offset) or max(kafka_offset) - min(kafka_offset) + 1 > count(distinct kafka_offset)`; `scripts/verify.sh:68` |
| Spark down longer than retention: failOnDataLoss=true fails the query | `streaming/spark_jobs/bronze_cdc_ingest.py:133-134` "Offsets that retention deleted before we read them are lost data: fail loudly." `failOnDataLoss`; `OPERATIONS.md:199` ; `docs/runbooks/spark-stalled.md:18`; https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#kafka-specific-configurations, "Whether to fail the query when it's possible that data is lost (e.g., topics are deleted, or offsets are out of range)." |
| retention deletes segments, not the topic (arrow "retention" to the red box) | https://kafka.apache.org/43/configuration/topic-configs/#retention.ms, "maximum time we will retain a log before we will discard old log segments to free up space" |

## Arrows

| Arrow | Evidence |
|---|---|
| PostgreSQL -> Connect, logical decoding | `connect/shop-connector.json:12` `pgoutput`; `ARCHITECTURE.md:76-77` "reads the WAL through a logical replication slot" |
| Connect -> partitions, produce | `ARCHITECTURE.md:77-78` "produces one topic per table, `oltp.shop.<table>`, keyed by primary key" |
| Connect -> connect-offsets, stores source offsets | the compose and Kafka Connect sources of the node above |
| partitions -> spark-bronze, poll | `streaming/spark_jobs/bronze_cdc_ingest.py:127-129` `readStream`, `subscribePattern`; `maxOffsetsPerTrigger` at `:132` |
| spark-bronze -> checkpoint, offsets per batch | the checkpoint node above; https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#fault-tolerance-semantics "The engine uses checkpointing and write-ahead logs to record the offset range of the data being processed in each trigger." |
| spark-bronze -> groups, no commit | the group node above |
| spark-bronze -> bronze, append | `streaming/spark_jobs/bronze_cdc_ingest.py:140` `writeStream`; `:147` `toTable` |
| bronze -> bronze_offsets_ok, read by | `scripts/chaos/lib.sh:234` `bronze_offsets_ok` reads `bronze.cdc_events` |
| topic -> lost, retention | the retention node above |

## Gaps

- The content of `s3a://lakehouse/checkpoints/bronze_cdc_ingest` (directories) was not listed and is not drawn.
- What Connect writes into `connect-offsets` is drawn as "the source position"; the record format is not described in the sources used.
- The date of the stand outputs is 04.12.2026 17:04 UTC; the diagram carries no dates.
