# Facts behind the order state diagram (d13)

The block below is the source of the diagram (Mermaid). Every state and transition maps to a file
and line of the repository (paths relative to the repository root). Facts come from reading the
repository only; the one measured fact is the read-only query below.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> created: INSERT into shop.orders
    created --> approved: 19 815 orders
    created --> canceled: 73
    approved --> shipped: 19 655
    approved --> canceled: 90
    approved --> invoiced: 39
    approved --> unavailable: 30
    approved --> processing: 1
    shipped --> delivered: 19 501

    note right of shipped
        Replayed share of the history only.
        154 orders stay in shipped.
        The other 80% are loaded at once
        with the final status, no transitions.
        Canceled before shipping also deletes the items.
    end note
```

Eight states, as in the `orders_status_check` constraint. Nine transition arrows, all observed in
the replayed part of the history (measured, below). The diagram draws no other path.

## Measured: paths of the replayed orders

Measured 2026-11-27, read-only select on `replay.schedule` in `postgres-oltp` (the part of the
history the replayer plays; the initial 80% is not in this table). Query:

```sql
with s as (
  select order_id,
         string_agg(case when kind = 'order_insert' then 'created' else detail end, '>' order by due_ts, seq) as path
  from replay.schedule
  where kind in ('order_insert', 'order_status')
  group by order_id
)
select path, count(*) as orders from s group by path order by orders desc;
```

| Path | Orders |
|---|---|
| created>approved>shipped>delivered | 19501 |
| created>approved>shipped | 154 |
| created>approved>canceled | 90 |
| created>canceled | 73 |
| created>approved>invoiced | 39 |
| created>approved>unavailable | 30 |
| created>approved>processing | 1 |

No other path exists in the result (7 rows, 19888 orders). Arrow counts in the diagram are sums of
these rows: created to approved 19501 + 154 + 90 + 39 + 30 + 1 = 19815; approved to shipped
19501 + 154 = 19655. The schedule lists every scheduled step; how many of the steps were already
played by the replayer at the time of the query is not part of this result.

| State or transition | Source | Quote |
|---|---|---|
| The eight allowed values | `oltp/migrations/001_schema.sql:43-47` | `constraint orders_status_check check (` ... `'created', 'approved', 'invoiced', 'processing',` `'shipped', 'delivered', 'canceled', 'unavailable'` |
| The same eight in the silver contract and the dbt test | `contracts/silver/orders.json:12`; `dbt/models/staging/_staging.yml:21-36` | `"enum": ["created", "approved", "invoiced", "processing", "shipped", "delivered", "canceled", "unavailable"]`; `a status outside the eight of the dataset is an error, not a warning.` |
| `[*] --> created` (new order) | `oltp/replayer/replay.py:42-47`; `oltp/replayer/load.py:76` | `select order_id, customer_id, 'created', order_purchase_timestamp, ...`; `select t0, 'order_insert', order_id, null from tl` |
| `created --> approved` | `oltp/replayer/load.py:78`; `oltp/replayer/replay.py:71-73` | `select t1, 'order_status', order_id, 'approved' from tl where t1 is not null`; `"approved": "update shop.orders o set order_status = 'approved', " "order_approved_at = r.order_approved_at "` |
| `approved --> shipped` | `oltp/replayer/load.py:80`; `oltp/replayer/replay.py:74-76` | `select t2, 'order_status', order_id, 'shipped' from tl where t2 is not null`; `order_delivered_carrier_date = r.order_delivered_carrier_date` |
| `shipped --> delivered` | `oltp/replayer/load.py:82`; `oltp/replayer/replay.py:77-79` | `select t3, 'order_status', order_id, 'delivered' from tl where t3 is not null`; `order_delivered_customer_date = r.order_delivered_customer_date` |
| Steps fire in this order, each at least one second after the previous | `oltp/replayer/load.py:45-48,50-69` | `each step is pushed to at least one second after the previous one` |
| Main-line step is a plain status UPDATE when no SQL is registered | `oltp/replayer/replay.py:81,163-168` | `PLAIN_STATUS = "update shop.orders set order_status = %s where order_id = %s"`; `sql = STATUS_SQL.get(status)` |
| Statuses canceled, unavailable, invoiced, processing are set by one extra event | `oltp/replayer/load.py:84-92` | `-- The status the dataset actually ends on, when the timeline above never reaches it:` `-- canceled, unavailable, invoiced, processing.` |
| The extra event comes from the last timeline state, only when the dataset status differs from it, one minute after the last step | `oltp/replayer/load.py:86-92` | `select coalesce(t3, t2, t1, t0) + interval '1 minute', 'order_status', order_id, order_status` ... `where order_status <> case when t3 is not null then 'delivered' when t2 is not null then 'shipped' when t1 is not null then 'approved' else 'created' end` |
| Canceled before shipping deletes the items (a note, not a transition) | `oltp/replayer/load.py:94-97`; `oltp/replayer/replay.py:87,179-180` | `-- Cancelling before anything shipped releases the reserved items: a real DELETE for silver.` `where order_status = 'canceled' and t2 is null`; `DELETE_ITEMS = "delete from shop.order_items where order_id = %s"` |

## Gaps

- Not drawn, by design: the initial share of history (80%, `replay_initial_share`) is copied into `shop.orders` with its final status already set, so those orders have no replayed transitions (`oltp/replayer/load.py:177-180`: `insert into shop.orders select * from replay.orders where order_purchase_timestamp <= %s`). Their statuses are not part of the measured paths.
- Orders that stay in shipped: 154 of the replayed orders have the path `created>approved>shipped` and no later step. No replayed order ends in created or approved. A path ending in `shipped` means the dataset status is `shipped`: the schedule holds every step of an order (`oltp/replayer/load.py:76-82`), the dataset status that the timeline does not reach is added as one more step (`load.py:86-92`), and the query reads the whole schedule (see Measured above). The replayer clock and the horizon (`oltp/replayer/replay.py:140-143`, `load.py:246`) decide only how many of these steps were played so far, not which steps exist.
- Allowed by the code, not seen in the data: a skipped step. When `order_approved_at` is null, `t2` is computed from `coalesce(t1, t0)` (`oltp/replayer/load.py:61-62`), and when `order_delivered_carrier_date` is null, `t3` from `coalesce(t2, t1, t0)` (`:66-67`), so `shipped` or `delivered` can follow an earlier state directly (created to shipped, created to delivered, approved to delivered). No such path appears in the measured table.
- Allowed by the code: the extra event takes any status of the dataset, not only the four named in the comment. It fires when the dataset status differs from the timeline status (`oltp/replayer/load.py:84-92`, `where order_status <> case when t3 is not null then 'delivered' ... else 'created' end`). The targets that appear in the measured result are approved to canceled, created to canceled, approved to invoiced, approved to unavailable and approved to processing. A delivered order without a delivery date also gets its `delivered` from this event, with the same status as the main line, so it looks like a normal path in the table (see the next item).
- Delivered orders without a delivery date: 6 in the replayed part, and on the diagram they are indistinguishable from the main path. The timeline step `t3` needs `order_delivered_customer_date` (`oltp/replayer/load.py:66-67`, `:82`), so the status `delivered` comes from the extra event (`:86-92`); the query reads only `detail`, so the path looks like a normal one. Measured 2026-11-27, read-only select:

    ```sql
    select count(*) from replay.orders o
    where o.order_status = 'delivered' and o.order_delivered_customer_date is null
      and exists (select 1 from replay.schedule s where s.order_id = o.order_id and s.kind = 'order_insert')
    ```

    Result: 6. The dbt definition counts such an order as delivered and not on time (`dbt/models/docs.md:25-26`).

- Late and duplicate injection do not change states: a delivered update can be postponed (`oltp/replayer/replay.py:196-205`, `replay_late_ratio`, default 0.0 at `oltp/replayer/settings.py:34`) and a status UPDATE can be repeated (`replay.py:169-176`), both leaving the status as it is. Not drawn.
- A soft delete of the order (`_is_deleted`, silver) is not an order status and is not drawn.

## Render

No render step: the Mermaid block above is the source; the page that embeds it renders it in the
browser. This folder has no `.d2` and no `.svg`.
