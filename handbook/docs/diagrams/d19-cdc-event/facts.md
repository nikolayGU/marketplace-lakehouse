# D19 anatomy of a CDC event: facts

Purpose: one UPDATE of a `shop.orders` row (shipped to delivered) from the WAL record to the Kafka record, with example fields. Level: data flow, one change. Paths are relative to the repository root. Example values come from `tests/fixtures/envelopes/orders_u.json` (shaped after records from the live topics, ids replaced) and are shortened.

## PostgreSQL side

| Diagram label | Evidence |
|---|---|
| PostgreSQL (wal_level=logical) | `docker/compose.yaml:62` `postgres -c wal_level=logical ...`. General: [wal_level](https://www.postgresql.org/docs/17/runtime-config-wal.html#GUC-WAL-LEVEL), "plus information needed to extract logical change sets from the WAL" (PostgreSQL 17) |
| WAL record, UPDATE shop.orders | `oltp/replayer/replay.py:77` `"delivered": "update shop.orders o set order_status = 'delivered', "`. General: [WAL intro](https://www.postgresql.org/docs/17/wal-intro.html#WAL-INTRO), changes "must be written only after those changes have been logged" |
| holds old and new row (REPLICA IDENTITY FULL) | `oltp/migrations/001_schema.sql:101` `alter table shop.orders replica identity full;`; `DECISIONS.md:244` ADR-018 "`REPLICA IDENTITY FULL` on all seven `shop` tables". General: [ALTER TABLE, REPLICA IDENTITY](https://www.postgresql.org/docs/17/sql-altertable.html#SQL-ALTERTABLE-REPLICA-IDENTITY), FULL "Records the old values of all columns in the row." |
| position: LSN | `contracts/cdc-envelope.schema.json:16` `lsn`. General: [pg_lsn](https://www.postgresql.org/docs/17/datatype-pg-lsn.html), "Internally, an LSN is a 64-bit integer, representing a byte position in the write-ahead log stream." |
| Logical slot shop_slot | `connect/shop-connector.json:14` `"slot.name": "shop_slot"` |
| keeps WAL from restart_lsn; reader confirms up to confirmed_flush_lsn | General: [logical decoding, replication slots](https://www.postgresql.org/docs/17/logicaldecoding-explanation.html#LOGICALDECODING-REPLICATION-SLOTS), "neither required WAL nor required rows from the system catalogs can be removed"; [pg_replication_slots](https://www.postgresql.org/docs/17/view-pg-replication-slots.html), `restart_lsn`: "oldest WAL which still might be required by the consumer of this slot and thus won't be automatically removed" and `confirmed_flush_lsn`: "The address (LSN) up to which the logical slot's consumer has confirmed receiving data." |
| arrow wal -> slot, "logical decoding" | General: [logical decoding](https://www.postgresql.org/docs/17/logicaldecoding-explanation.html#LOGICALDECODING-EXPLANATION-LOG-DEC), "the process of extracting all persistent changes to a database's tables" |
| arrow slot -> pgoutput, "plugin.name pgoutput" | `connect/shop-connector.json:12` `"plugin.name": "pgoutput"`. General: [logical replication protocol](https://www.postgresql.org/docs/17/protocol-logical-replication.html#PROTOCOL-LOGICAL-REPLICATION), "`pgoutput` is the standard one used for the built-in logical replication." |
| publication shop_publication, schema shop | `oltp/init/01-debezium.sh:21` `create publication shop_publication for tables in schema shop;`; `connect/shop-connector.json:13` `"publication.name": "shop_publication"` |
| and cdc.debezium_signal | `oltp/migrations/002_debezium_signal.sql:15` `alter publication shop_publication add table cdc.debezium_signal;`; `connect/shop-connector.json:19` `"signal.data.collection": "cdc.debezium_signal"` |

## Debezium and the Kafka record

| Diagram label | Evidence |
|---|---|
| Debezium PostgreSQL connector (Kafka Connect) | `connect/shop-connector.json:4` `io.debezium.connector.postgresql.PostgresConnector`; arrow "stream": [Debezium 3.5, pgoutput](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-pgoutput), "a logical replication stream mode, called `pgoutput` that is natively supported by PostgreSQL." |
| JsonConverter, no schema registry | `connect/shop-connector.json:24` `value.converter`; `:26` `value.converter.schemas.enable`; `DECISIONS.md:198` ADR-012 "No Schema Registry" |
| Heartbeat every 10 s | `connect/shop-connector.json:18` `"heartbeat.interval.ms": "10000"`. General: [Debezium 3.5, heartbeat.interval.ms](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-property-heartbeat-interval-ms), "Controls how frequently the connector sends heartbeat messages to a Kafka topic." |
| Signals arrive as rows of cdc.debezium_signal (execute-snapshot) | `connect/shop-connector.json:19` `signal.data.collection`; `connect/snapshot.sh:30` `'execute-snapshot'`; `oltp/migrations/002_debezium_signal.sql:1-2` "A row inserted here asks the running connector to do something". The row travels the same stream already drawn as "stream" |
| dashed arrow from the connector to the note, "heartbeat record to Kafka, confirmed LSN to the database" | `connect/register.sh:24` "Debezium publishes heartbeats to `<heartbeat.topics.prefix>.<topic.prefix>`"; the topic name `__debezium-heartbeat.oltp` is created at `connect/register.sh:33`. General: [Debezium 3.5, heartbeat.interval.ms](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-property-heartbeat-interval-ms), "enables the connector to send the latest retrieved LSN to the database". The connector is the sender in both directions; the note is not a data source |
| Kafka record, topic oltp.shop.orders | `connect/shop-connector.json:11` `"topic.prefix": "oltp"`; `ARCHITECTURE.md:77-78` "one topic per table, `oltp.shop.<table>`, keyed by primary key" |
| key {"order_id": "order-1"}, primary key columns | `tests/fixtures/envelopes/orders_u.json:3` `"order_id": "order-1"`; `tests/unit/test_envelope.py:54` `test_kafka_key_is_the_primary_key_in_order`; `contracts/README.md:15` `x-primary-key` "in Kafka key order"; `tests/unit/test_bronze_cdc_ingest.py:99` `b'{"order_id":"o1"}'` |
| same key, same partition | `docs/interview-notes.md:19` question 1: "A producer that keys by primary key sends every change of one row to the same partition"; general: Kafka orders records only inside one partition |
| value: the envelope | `contracts/cdc-envelope.schema.json:4` "Debezium PostgreSQL envelope as consumed by bronze_cdc_ingest" |
| op: "u" (c, u, d, r) | `contracts/cdc-envelope.schema.json:8` `"op": {"enum": ["c", "u", "d", "r"]}`; `tests/fixtures/envelopes/orders_u.json:45` `"op": "u"`. General: [Debezium 3.5, events](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-create-events), "`r` = read (applies to only snapshots)" |
| before: order_status "shipped"; after: "delivered" | `tests/fixtures/envelopes/orders_u.json:6` `"before"`, `:9` `"order_status": "shipped"`, `:16` `"after"`, `:19` `"order_status": "delivered"`; `DECISIONS.md:245` ADR-018 "a status change from `shipped` to `delivered`". General: [Debezium 3.5, create events](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-create-events), `before`: "state of the row before the event occurred" |
| source.lsn: 1110641816 | `contracts/cdc-envelope.schema.json:16` `lsn`; `tests/fixtures/envelopes/orders_u.json:39` `"lsn": 1110641816`. General: Debezium 3.5 events page, `source.lsn`: "Offset of the operation in the database log." |
| source.sequence: "[prev commit, this LSN]" | `contracts/cdc-envelope.schema.json:17` `sequence`; `DECISIONS.md:335` ADR-022. General: Debezium 3.5 events page, "The first value is always the last committed LSN, the second value is always the current LSN." |
| ts_ms: connector processing time | `contracts/cdc-envelope.schema.json:9` `ts_ms`. General: Debezium 3.5 events page, "the time at which the connector processed the event." |
| (JSON, decimals as double) is not drawn on the value box: the connector setting is named in the lesson | `connect/shop-connector.json:21` `"decimal.handling.mode": "double"` |

Layer colors, the dashed arrow and the legend are drawing conventions. The legend entries (group, PostgreSQL side, Debezium and record key, record value, note, data flow, control or heartbeat arrow) name the classes used above; they carry no repository fact of their own.

## Gaps

- The values in the example (`order-1`, `1110641816`) are fixture values, not a live read. The sequence is shown as a schematic `[prev commit, this LSN]`, the fixture holds two numbers.
- The partition and offset of a record are not drawn: they are assigned by Kafka, bronze stores them (`streaming/spark_jobs/bronze_cdc_ingest.py:99-100` `kafka_partition`, `kafka_offset`). D10 shows them.
- The heartbeat record and the signal path are drawn as a note, not as a sequence: their topics and record shape are not sourced here.
- The `transaction`, `source.version`, `txId`, `ts_us` and `ts_ns` fields of the envelope are left out.
- Delete events (`op` d, no tombstone, `tombstones.on.delete` false, `connect/shop-connector.json:20`) are not drawn: the diagram follows an UPDATE.

## Render

`handbook/build.sh` draws `enterprise.svg` from `enterprise.d2` and a dark PNG from `dark.d2`; no `dark.svg`. By hand, from this folder: `d2 enterprise.d2 enterprise.svg`.
