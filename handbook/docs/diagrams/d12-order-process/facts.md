# Order process (BPMN): facts, evidence, render

Title: Marketplace order lifecycle. Level: business process, one order across four participants. Purpose: show for business and system analysts how one order moves between customer, marketplace, seller and carrier, and which column records each step. Only steps present in the project data and replayer are drawn. The technical message sequence (CDC, Kafka) is out of scope and belongs to a separate sequence diagram.

Files: `order-process.bpmn` (source, BPMN 2.0 XML with BPMNDI), `order-process.svg` (render; the PNG is made by the same script into a temporary folder and is not kept), `build_bpmn.py` (generates the .bpmn from an element table), `render_bpmn.py` (bpmn-js in headless Chromium).

## Lanes

| Lane | Why it is a participant | Evidence |
|---|---|---|
| Customer | places the order, pays, answers the survey with a score | `customers` table, `orders.customer_id`, `payments`, `reviews` (`oltp/migrations/001_schema.sql:7-13,36,62-72,76-86`) |
| Marketplace | approves, marks canceled or unavailable, sends the satisfaction survey, owns the status | `orders.order_status`, `order_approved_at` (`001_schema.sql:37,39`); survey: Kaggle description, see Sources |
| Seller | prepares the items | `sellers` table, `order_items.seller_id`, `shipping_limit_date` (`001_schema.sql:15-20,55-56`) |
| Carrier | picks up and delivers | `orders.order_delivered_carrier_date`, `order_delivered_customer_date` (`001_schema.sql:40-41`) |

The carrier has no table of its own. Its lane is an inference from the two `order_delivered_*` columns (see Gaps).

## Steps (tasks and events)

| Element | Column or table that records it | Evidence (file:line, quote) |
|---|---|---|
| Start "Customer buys" | `orders.order_purchase_timestamp`, `order_status = created` | `oltp/replayer/replay.py:45` `select order_id, customer_id, 'created', order_purchase_timestamp, ...`; the purchase timestamp is the first event of the timeline, `oltp/replayer/load.py:76` `select t0, 'order_insert', order_id, null from tl` |
| Task "Place order and pay" | `payments.payment_type`, `payment_value` | `replay.py:64-65` `insert into shop.payments select * from replay.payments where order_id = %s`; types `credit_card, boleto, voucher, debit_card, not_defined` (`001_schema.sql:70`) |
| Task "Approve order" | `orders.order_approved_at`, `order_status = approved` | `replay.py:71-73` `set order_status = 'approved', order_approved_at = r.order_approved_at` |
| Gateway "Order outcome?" (canceled / unavailable / otherwise) | `orders.order_status` | `001_schema.sql:43-48` status check lists `canceled`, `unavailable`; `load.py:84-92` the dataset's final status is written when the timeline does not reach it; `dbt/models/docs.md:9-10` GMV excludes "neither `canceled` nor `unavailable`" |
| Task "Mark order canceled" | `order_status = canceled` | `replay.py:81` `update shop.orders set order_status = %s where order_id = %s` (plain status path). No cancel time or initiator column exists in `001_schema.sql:34-49` |
| Task "Mark order unavailable" | `order_status = unavailable` | same plain status path, `replay.py:81`; `load.py:84-85` "canceled, unavailable, invoiced, processing" |
| Task "Assign items to the seller" | `order_items.seller_id`, `shipping_limit_date`, written in the same insert as the order (`replay.py:62-63` `insert into shop.order_items select * from replay.order_items`; initial load `load.py:183-186`) | `001_schema.sql:55-56`. There is no seller timestamp: `shipping_limit_date` is a deadline |
| Task "Pick up from seller" | `orders.order_delivered_carrier_date`, `order_status = shipped` | `replay.py:74-76` `set order_status = 'shipped', order_delivered_carrier_date = ...` |
| Task "Deliver to customer" | `orders.order_delivered_customer_date`, `order_status = delivered` | `replay.py:77-79` `set order_status = 'delivered', order_delivered_customer_date = ...` |
| Gateway "Delivered by estimated date?" (on time / late) and its join | compare `order_delivered_customer_date` with `order_estimated_delivery_date` | `dbt/models/docs.md:23-26` on-time rate, `docs.md:53-55` late orders; `dbt/models/marts/fct_orders.sql:29-33` `cast(order_delivered_customer_date as date) > cast(order_estimated_delivery_date as date)`; estimate is set at purchase, `replay.py:44,45` |
| Task "Send satisfaction survey" (Marketplace) | `reviews.review_creation_date` | Kaggle: "the customer gets a satisfaction survey by email" (see Sources); `001_schema.sql:82`. The survey goes to every customer after delivery or once the estimated date is due, so it comes before the answer gateway |
| Gateway "Survey answered?" | a `reviews` row with an answer exists or not | `001_schema.sql:76-86`; `replay.py:83-86` `insert into shop.reviews ...`; 1979 of 2000 sample orders have a review, 21 have none (see check below) |
| Task "Answer the survey with a score" (Customer) | `reviews.review_score` (1 to 5), `review_answer_timestamp` | `001_schema.sql:79,83,85`; Kaggle: "where he can give a note for the purchase experience" |
| Gateway "Picked up in the data?" and end "Order left open in the data" | last known `order_status` is `invoiced` or `processing` (no carrier date) | `load.py:84-92` writes the dataset's final status when the timeline does not reach it; `001_schema.sql:43-48`. 13 of 2000 sample orders (see check below) |
| Gateway "Delivered in the data?" and end "Order left open in the data" | last known `order_status = shipped`, no customer date | `replay.py:74-76`, `load.py:84-92`. 27 of 2000 sample orders (see check below) |
| Ends "Order canceled", "Order unavailable", "Order closed", "Closed without review", "Order left open in the data" (two places) | terminal `order_status` (`canceled`, `unavailable`) or the end of the review path | `001_schema.sql:43-48` |

Sources: Kaggle dataset page `https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce` (opened 2026-11-27): "Once the customer receives the product, or the estimated delivery date is due, the customer gets a satisfaction survey by email where he can give a note for the purchase experience and write down some comments." Column descriptions from `https://pavelgrigoryevds.github.io/olist-deep-dive/contents/01_data_description_and_exploration/01_data_description.html` (opened 2026-11-27): `review_creation_date` "Date the review was created", answer column "Date the review was answered" (the page misspells it `review_answer_time_daysstamp`). Neither source says who answers or what the creation date means exactly. The diagram reads it as: marketplace creates the survey record (creation date), customer answers it with a score (answer timestamp). This is an interpretation of the description, not a stored fact; the answer actor is the one that gives the score.

Dates in the data are shifted by one constant, so the diagram names columns, not calendar dates (`dbt/models/docs.md:1-4`; `DECISIONS.md:40-45`, ADR-001: "shift dates to end today ... replay 20% on a virtual clock").

Event order comes from the Olist timestamps: `load.py:45-48` "each step is pushed to at least one second after the previous one" because "1 359 orders reach the carrier before they are approved". The diagram draws the logical order, not the raw timestamps.

## Annotations in the diagram

- "Orders left open": the dataset keeps the last known status (shipped 27, invoiced and processing 13 of 2000 sample orders; none in created or approved). `invoiced` and `processing` are allowed by `001_schema.sql:45-46`, written as a final status by `load.py:84-92`; they have no timestamp column, so they are not drawn as steps.
- "canceled, unavailable: written 1 minute after the last step": `load.py:86` `coalesce(t3, t2, t1, t0) + interval '1 minute'`. Approval may be missing because `t1` can be null.
- "about 1 review in 256 is deleted 3 days after creation" (marked "Replayer, not in Olist data"): `load.py:104-109` `+ interval '3 days'` ... `where substr(md5(review_id), 1, 2) = '00'`; replayer-injected, `replay.py:88,181-182`, `dbt/models/docs.md:37` "reviews that were not removed". Two hex characters give 1/256 (arithmetic, not a measured rate).

## Check on the committed sample (read-only, `data/sample`)

Command: `uv run --no-project python -I` with the standard `csv` and `collections.Counter`, reading `data/sample/olist_orders_dataset.csv` (count by `order_status`) and `data/sample/olist_order_reviews_dataset.csv` (set of `order_id` with a review; orders outside it have none). Output on 2 000 orders: statuses delivered 1931, shipped 27, unavailable 16, canceled 13, invoiced 7, processing 6, created 0, approved 0; orders without any review 21 (delivered 18, shipped 2, invoiced 1), with at least one review 1979; canceled without a carrier date 11 of 13; delivered with customer date later than estimate 159 (date-time comparison, not by calendar date). Orders left open in the data: shipped 27 plus invoiced and processing 13, 40 in total. This shows that every gateway branch is populated. These are sample counts, not live-run numbers; status `measured` does not apply.

Orders whose last status would be `created` or `approved` also stay open; none exist in the sample, so no branch is drawn for them.

## Gaps

- The carrier is not an entity in the data. Lane and tasks are inferred from `order_delivered_carrier_date` and `order_delivered_customer_date`. `data/README.md:4-6` lists items, payments, reviews, customers, products, sellers; no carrier.
- The seller has no own timestamp. "Assign items to the seller" shows the assignment and the deadline written at order creation; the actual hand-over to the carrier appears only as `order_delivered_carrier_date`, drawn on the Carrier lane.
- The customer's receipt of goods has no separate column; it is the same event as `order_delivered_customer_date`.
- Cancel and unavailable: the data does not say when or by whom. They come from one outcome gateway placed after "Approve order" for readability; approval may be missing (`load.py:53`, `84-92`), and the status can follow any step.
- Reviews exist for any order status (`load.py:99-102`; in the sample, canceled, unavailable and processing orders have them), the diagram draws the survey after delivery only (annotated).
- The survey steps and their order rest on the Kaggle description and an interpretation of two column names (see Sources); neither source says who the actor of `review_creation_date` is. The replayer inserts the review as one row (`replay.py:83-86`), with no separate answer step.
- The two open-order ends are drawn at the step where the order stops. The data does not say whether such an order is still in progress or was abandoned: it only keeps the last status.
- Payment is drawn together with placing the order. The data has no payment time and no refund step.
- The source schema has `sales_channel` added mid-stream by the replayer (`oltp/migrations/evolution/003_orders_sales_channel.sql`, `replay.py:50-59`, md5-assigned values): synthetic, not a business step, not drawn.
- The replayer can postpone a `delivered` event and write a byte-identical duplicate update (`replay.py:171-176,197-206`): test injections, not business steps, not drawn.
- Item-level statuses and multi-seller orders are not drawn: one order can have several `order_items` rows with different sellers (`001_schema.sql:51-60`); the diagram shows one seller lane for all of them.

## Render

Run from this folder (`handbook/docs/diagrams/d12-order-process`). Vendor and tool paths are relative placeholders: `../../../../../bpmn-tools/` stands for any folder outside the repo.

```
mkdir -p ../../../../../bpmn-tools/dl ../../../../../bpmn-tools/browsers
curl -sfL -o ../../../../../bpmn-tools/dl/bpmn-viewer.production.min.js \
  https://unpkg.com/bpmn-js@18.6.2/dist/bpmn-viewer.production.min.js
export PLAYWRIGHT_BROWSERS_PATH=../../../../../bpmn-tools/browsers
uv run --no-project --with playwright python -m playwright install chromium
python3 build_bpmn.py order-process.bpmn
mkdir -p ../../../../../bpmn-tools/out
uv run --no-project --with playwright python render_bpmn.py \
  order-process.bpmn ../../../../../bpmn-tools/dl/bpmn-viewer.production.min.js ../../../../../bpmn-tools/out
cp ../../../../../bpmn-tools/out/order-process.svg .
```

Resolve `PLAYWRIGHT_BROWSERS_PATH` to an absolute path first if your shell needs it. On a host without the Chromium system libraries (here `libnspr4`, `libnss3`, `libasound2`) download the .deb files with `apt-get download`, unpack them with `dpkg -x` into a local folder and set `LD_LIBRARY_PATH` to its `usr/lib/x86_64-linux-gnu`. Nothing is installed system-wide and nothing is added to `pyproject.toml`.

`render_bpmn.py` loads the XML into bpmn-js, calls `importXML` and `saveSVG`, then screenshots the SVG at 2000 px width. It prints import warnings (none on the final run).

## Tools and measurements (run on 2026-11-26, WSL2 Ubuntu 26.04, 8 cores)

| Item | Version | License | Size |
|---|---|---|---|
| bpmn-js viewer bundle | 18.6.2 (pinned; the npm latest is higher) | bpmn.io license: MIT terms plus a rule that the bpmn.io watermark in rendered diagrams must stay (`LICENSE` of the package) | 183 337 B, downloaded in 0.48 s |
| Playwright for Python | 1.65.2 (via `uv run --with`) | Apache-2.0 (upstream; not re-checked here) | in the uv cache |
| Chromium headless shell | 159.0.8154.6 (build 1255) | BSD-style (upstream; not re-checked here) | download 125.7 MiB; `playwright install chromium` also fetched full Chromium and ffmpeg, 700 MB on disk in total (282 MB shell, 414 MB Chromium, 5 MB ffmpeg) |
| Missing system libs | `libnspr4`, `libnss3`, `libasound2t64` from the Ubuntu archive | upstream licenses | 2 048 kB of .deb files |

Time: `playwright install chromium` 71.3 s, peak 179 MB RSS; .deb download 2.3 s; one render run 0.7 to 1.0 s wall, peak 136 MB RSS as reported by `/usr/bin/time -f "%e s, %M KB"` (largest single process, Chromium children may not be fully counted).

The bpmn.io license requires the watermark in the bpmn-js viewer UI; the exported SVG carries only an XML comment `created with bpmn-js / http://bpmn.io`. When the site shows the diagram through the viewer, the watermark stays visible.

## Edit visually

- demo.bpmn.io in a browser: open the `.bpmn` file, edit, export. The file stays local, the page does not upload it. It is the same bpmn-js, same license terms.
- Camunda Modeler (desktop): open `order-process.bpmn`, edit, save. It is free to use (MIT per upstream; not re-checked here). Pure BPMN 2.0, no Camunda extension attributes, so the file opens as a plain BPMN diagram.
- After a visual edit the file diverges from `build_bpmn.py`. Pick one source of truth: either keep editing the `.bpmn` by hand and drop the generator, or change the element table and regenerate.
- To refresh the SVG after any edit, run the last two commands from the Render section.
