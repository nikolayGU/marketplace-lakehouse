"""Generate order-process.bpmn (BPMN 2.0 XML with BPMNDI) from a small element table.

Usage, from this folder:

    python3 build_bpmn.py order-process.bpmn

Edit the tables below (lanes, nodes, flows, data objects, notes) and rerun. Coordinates are
absolute pixels; flow waypoints and label boxes are written by hand.
"""

import sys
from xml.sax.saxutils import escape, quoteattr

Box = tuple[int, int, int, int]
Point = tuple[int, int]

shapes: dict[str, tuple] = {}  # node id -> (x, y, w, h, label box, marker visible)
nodes: list[tuple] = []  # (kind, id, name, lane)
flows: list[tuple] = []  # (id, source, target, waypoints, name, label box)


def node(kind, id, name, x, y, w, h, lane=None, label=None, marker=False):
    shapes[id] = (x, y, w, h, label, marker)
    nodes.append((kind, id, name, lane))


def task(id, name, x, y, lane, w=120, h=70):
    node("task", id, name, x, y, w, h, lane=lane)


def gate(id, name, cx, cy, lane, label):
    node("exclusiveGateway", id, name, cx - 25, cy - 25, 50, 50, lane, label, marker=True)


def event(kind, id, name, cx, cy, lane, label):
    node(kind, id, name, cx - 18, cy - 18, 36, 36, lane=lane, label=label)


def flow(id, src, tgt, pts, name="", label=None):
    flows.append((id, src, tgt, pts, name, label))


LANES = [
    ("Lane_Customer", "Customer", 80, 200),
    ("Lane_Market", "Marketplace", 280, 340),
    ("Lane_Seller", "Seller", 620, 175),
    ("Lane_Carrier", "Carrier", 795, 215),
]
POOL_X, POOL_W = 160, 1830
# --- customer
event("startEvent", "Start", "Customer buys", 255, 200, "Lane_Customer", (210, 222, 90, 27))
task("T_Place", "Place order and pay", 300, 165, "Lane_Customer")
task("T_Answer", "Answer the survey with a score", 1700, 165, "Lane_Customer")
event("endEvent", "End_Closed", "Order closed", 1900, 200, "Lane_Customer", (1855, 222, 90, 14))
# --- marketplace
task("T_Approve", "Approve order", 480, 485, "Lane_Market")
gate("G_Outcome", "Order outcome?", 680, 520, "Lane_Market", (588, 462, 88, 27))
task("T_Cancel", "Mark order canceled", 760, 315, "Lane_Market")
event("endEvent", "End_Canceled", "Order canceled", 940, 350, "Lane_Market", (962, 343, 90, 14))
task("T_Unavail", "Mark order unavailable", 800, 485, "Lane_Market")
event("endEvent", "End_Unavail", "Order unavailable", 1000, 520, "Lane_Market", (1022, 506, 90, 27))
task("T_Survey", "Send satisfaction survey", 1580, 485, "Lane_Market")
gate("G_Answered", "Survey answered?", 1760, 520, "Lane_Market", (1692, 455, 62, 27))
event(
    "endEvent",
    "End_NoReview",
    "Closed without review",
    1868,
    520,
    "Lane_Market",
    (1823, 540, 90, 27),
)
# --- seller, carrier
task("T_Prepare", "Assign items to the seller", 620, 645, "Lane_Seller")
gate("G_Picked", "Picked up in the data?", 680, 757, "Lane_Seller", (560, 736, 95, 27))
event(
    "endEvent",
    "End_Open1",
    "Order left open in the data",
    790,
    757,
    "Lane_Seller",
    (814, 743, 90, 27),
)
task("T_Pickup", "Pick up from seller", 620, 825, "Lane_Carrier")
task("T_Deliver", "Deliver to customer", 860, 825, "Lane_Carrier")
gate("G_Delivered", "Delivered in the data?", 790, 860, "Lane_Carrier", (800, 912, 100, 27))
event(
    "endEvent",
    "End_Open2",
    "Order left open in the data",
    790,
    975,
    "Lane_Carrier",
    (814, 961, 90, 27),
)
gate("G_Late", "Delivered by estimated date?", 1290, 860, "Lane_Carrier", (1305, 892, 100, 40))
gate("G_Join", "", 1440, 860, "Lane_Carrier", None)

flow("F1", "Start", "T_Place", [(273, 200), (300, 200)])
flow("F2", "T_Place", "T_Approve", [(360, 235), (360, 520), (480, 520)])
flow("F3", "T_Approve", "G_Outcome", [(600, 520), (655, 520)])
flow(
    "F4",
    "G_Outcome",
    "T_Cancel",
    [(680, 495), (680, 350), (760, 350)],
    "canceled",
    (690, 430, 55, 14),
)
flow("F5", "G_Outcome", "T_Unavail", [(705, 520), (800, 520)], "unavailable", (712, 500, 80, 14))
flow("F6", "G_Outcome", "T_Prepare", [(680, 545), (680, 645)], "otherwise", (690, 600, 55, 14))
flow("F7", "T_Cancel", "End_Canceled", [(880, 350), (922, 350)])
flow("F11", "T_Unavail", "End_Unavail", [(920, 520), (982, 520)])
flow("F12", "T_Prepare", "G_Picked", [(680, 715), (680, 732)])
flow("F12a", "G_Picked", "T_Pickup", [(680, 782), (680, 825)], "yes", (688, 795, 24, 14))
flow("F12b", "G_Picked", "End_Open1", [(705, 757), (772, 757)], "no", (730, 740, 20, 14))
flow("F13", "T_Pickup", "G_Delivered", [(740, 860), (765, 860)])
flow("F13a", "G_Delivered", "T_Deliver", [(815, 860), (860, 860)], "yes", (825, 842, 24, 14))
flow("F13b", "G_Delivered", "End_Open2", [(790, 885), (790, 957)], "no", (798, 895, 20, 14))
flow("F14", "T_Deliver", "G_Late", [(980, 860), (1265, 860)])
flow("F15", "G_Late", "G_Join", [(1315, 860), (1415, 860)], "on time", (1330, 840, 60, 14))
flow(
    "F16",
    "G_Late",
    "G_Join",
    [(1290, 885), (1290, 990), (1440, 990), (1440, 885)],
    "late",
    (1350, 972, 30, 14),
)
flow("F17", "G_Join", "T_Survey", [(1465, 860), (1500, 860), (1500, 520), (1580, 520)])
flow("F18", "T_Survey", "G_Answered", [(1700, 520), (1735, 520)])
flow("F19", "G_Answered", "T_Answer", [(1760, 495), (1760, 235)], "yes", (1768, 400, 24, 14))
flow("F20", "G_Answered", "End_NoReview", [(1785, 520), (1850, 520)], "no", (1800, 500, 20, 14))
flow("F21", "T_Answer", "End_Closed", [(1820, 200), (1882, 200)])


# data objects: id, task, annotation text, icon xy, annotation box, task-side association points
# The annotation box sits right of the icon: bpmn-js fixes data object label width,
# annotations keep theirs.
def data_object(id, t, text, x, y, w, ap, left=False):
    height = 14 * (text.count("\n") + 1) + 16
    note_x = x - 10 - w if left else x + 38
    return (id, t, text, (x, y), (note_x, y - 4, w, height), ap)


DOS = [
    data_object(
        "D_Purchase",
        "T_Place",
        "orders.order_purchase_timestamp\npayments.payment_type, payment_value",
        320,
        100,
        300,
        [(350, 165), (334, 136)],
    ),
    data_object(
        "D_Approved",
        "T_Approve",
        "orders.order_approved_at\norder_status = approved",
        425,
        395,
        190,
        [(500, 485), (439, 431)],
    ),
    data_object(
        "D_Cancel",
        "T_Cancel",
        "orders.order_status\n= canceled",
        770,
        400,
        150,
        [(790, 385), (784, 400)],
    ),
    data_object(
        "D_Unavail",
        "T_Unavail",
        "orders.order_status = unavailable",
        810,
        565,
        230,
        [(830, 555), (824, 565)],
    ),
    data_object(
        "D_Items",
        "T_Prepare",
        "order_items.seller_id, shipping_limit_date\n"
        "written when the order is created (assignment,\n"
        "deadline), not a time of dispatch",
        770,
        665,
        390,
        [(740, 680), (770, 683)],
    ),
    data_object(
        "D_Carrier",
        "T_Pickup",
        "orders.order_delivered_carrier_date\norder_status = shipped",
        610,
        915,
        270,
        [(650, 895), (624, 915)],
        left=True,
    ),
    data_object(
        "D_Customer",
        "T_Deliver",
        "orders.order_delivered_customer_date\norder_status = delivered",
        920,
        915,
        290,
        [(930, 895), (934, 915)],
    ),
    data_object(
        "D_Survey",
        "T_Survey",
        "reviews.review_creation_date",
        1590,
        575,
        250,
        [(1610, 555), (1604, 575)],
    ),
    data_object(
        "D_Answer",
        "T_Answer",
        "reviews.review_score\nreviews.review_answer_timestamp",
        1710,
        92,
        230,
        [(1730, 165), (1724, 128)],
    ),
]
NOTES = [
    (
        "N_Title",
        "Marketplace order lifecycle (Olist data, replayed into the shop schema). "
        "Purpose: show how one order moves between customer, marketplace, seller and carrier, "
        "and which column records each step. Only steps present in the data are drawn.",
        (160, 10, 900, 60),
        None,
        None,
    ),
    (
        "N_Open",
        "Orders left open: the dataset keeps the last known status. Of 2000 sample orders, 27 "
        "stay in shipped and 13 in invoiced or processing; none in created or approved. "
        "Invoiced and processing have no timestamp column, so they are not drawn as steps.",
        (230, 645, 330, 90),
        None,
        None,
    ),
    (
        "N_Survey",
        "The survey goes to every customer after delivery or once the estimated date is due "
        "(Olist dataset description). 1979 of 2000 sample orders have a review.",
        (1790, 300, 195, 100),
        None,
        None,
    ),
    (
        "N_Cancel",
        "The data keeps only the final status: no cancel time, no initiator. The replayer "
        "writes canceled or unavailable 1 minute after the last step the order reached, so "
        "approval may be missing.",
        (240, 562, 420, 52),
        None,
        None,
    ),
    (
        "N_Release",
        "Replayer, not in Olist data: a cancel before carrier pickup also deletes the order_items "
        "rows (2 minutes later), only for replayed orders.",
        (1080, 318, 300, 70),
        "T_Cancel",
        [(1230, 318), (1230, 300), (840, 300), (840, 315)],
    ),
    (
        "N_Late",
        "on time: date(order_delivered_customer_date) <= date(order_estimated_delivery_date)",
        (1170, 797, 330, 36),
        "G_Late",
        [(1290, 833), (1290, 836)],
    ),
    (
        "N_AnyStatus",
        "Reviews exist for orders of any status, not only delivered. Drawn after delivery "
        "for readability.",
        (1140, 565, 240, 52),
        None,
        None,
    ),
    (
        "N_Withdraw",
        "Replayer, not in Olist data: about 1 review in 256 is deleted 3 days after creation.",
        (1530, 330, 210, 70),
        "T_Survey",
        [(1620, 400), (1620, 485)],
    ),
]


def esc(text: str) -> str:
    return escape(text).replace("\n", "&#10;")


def bounds(x: int, y: int, w: int, h: int) -> str:
    return f'<dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}" />'


def label_xml(box: Box | None) -> str:
    return f"<bpmndi:BPMNLabel>{bounds(*box)}</bpmndi:BPMNLabel>" if box else ""


def waypoints(points: list[Point]) -> str:
    return "".join(f'<di:waypoint x="{x}" y="{y}" />' for x, y in points)


NS = (
    'xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
    'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
    'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
    'xmlns:di="http://www.omg.org/spec/DD/20100524/DI"'
)


def build() -> list[str]:
    xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<bpmn:definitions {NS} id="Definitions_1" targetNamespace="http://bpmn.io/schema/bpmn">',
        '  <bpmn:collaboration id="Collab_1">',
        '    <bpmn:participant id="Pool_Order" name="Marketplace order" '
        'processRef="Process_Order" />',
        "  </bpmn:collaboration>",
        '  <bpmn:process id="Process_Order" isExecutable="false">',
        '    <bpmn:laneSet id="LaneSet_1">',
    ]
    for lane_id, lane_name, _, _ in LANES:
        xml.append(f'      <bpmn:lane id="{lane_id}" name="{lane_name}">')
        for _, node_id, _, node_lane in nodes:
            if node_lane == lane_id:
                xml.append(f"        <bpmn:flowNodeRef>{node_id}</bpmn:flowNodeRef>")
        xml.append("      </bpmn:lane>")
    xml.append("    </bpmn:laneSet>")

    incoming: dict[str, list[str]] = {}
    outgoing: dict[str, list[str]] = {}
    for flow_id, source, target, *_ in flows:
        outgoing.setdefault(source, []).append(flow_id)
        incoming.setdefault(target, []).append(flow_id)
    objects_of: dict[str, list[tuple]] = {}
    for obj in DOS:
        objects_of.setdefault(obj[1], []).append(obj)

    for kind, node_id, name, _ in nodes:
        attrs = f'id="{node_id}" name={quoteattr(name)}' if name else f'id="{node_id}"'
        if kind == "exclusiveGateway":
            direction = "Diverging" if len(outgoing.get(node_id, [])) > 1 else "Converging"
            attrs += f' gatewayDirection="{direction}"'
        xml.append(f"    <bpmn:{kind} {attrs}>")
        xml += [f"      <bpmn:incoming>{f}</bpmn:incoming>" for f in incoming.get(node_id, [])]
        xml += [f"      <bpmn:outgoing>{f}</bpmn:outgoing>" for f in outgoing.get(node_id, [])]
        for obj in objects_of.get(node_id, []):
            xml.append(
                f'      <bpmn:dataOutputAssociation id="A_{obj[0]}">'
                f"<bpmn:targetRef>{obj[0]}_ref</bpmn:targetRef></bpmn:dataOutputAssociation>"
            )
        xml.append(f"    </bpmn:{kind}>")
    for flow_id, source, target, _, name, _ in flows:
        name_attr = f" name={quoteattr(name)}" if name else ""
        xml.append(
            f'    <bpmn:sequenceFlow id="{flow_id}"{name_attr} '
            f'sourceRef="{source}" targetRef="{target}" />'
        )
    for obj in DOS:
        xml.append(
            f'    <bpmn:dataObjectReference id="{obj[0]}_ref" dataObjectRef="{obj[0]}" />\n'
            f'    <bpmn:dataObject id="{obj[0]}" />'
        )
    for obj in DOS:
        xml.append(
            f'    <bpmn:textAnnotation id="N_{obj[0]}"><bpmn:text>{esc(obj[2])}</bpmn:text>'
            "</bpmn:textAnnotation>\n"
            f'    <bpmn:association id="As_{obj[0]}" sourceRef="{obj[0]}_ref" '
            f'targetRef="N_{obj[0]}" />'
        )
    for note_id, text, _, target, _ in NOTES:
        xml.append(
            f'    <bpmn:textAnnotation id="{note_id}"><bpmn:text>{esc(text)}</bpmn:text>'
            "</bpmn:textAnnotation>"
        )
        if target:
            xml.append(
                f'    <bpmn:association id="As_{note_id}" sourceRef="{target}" '
                f'targetRef="{note_id}" />'
            )
    xml.append("  </bpmn:process>")
    xml.append(
        '  <bpmndi:BPMNDiagram id="Diagram_1">'
        '<bpmndi:BPMNPlane id="Plane_1" bpmnElement="Collab_1">'
    )

    xml.append(
        '    <bpmndi:BPMNShape id="S_Pool" bpmnElement="Pool_Order" isHorizontal="true">'
        f"{bounds(POOL_X, 80, POOL_W, 930)}</bpmndi:BPMNShape>"
    )
    for lane_id, _, y, h in LANES:
        xml.append(
            f'    <bpmndi:BPMNShape id="S_{lane_id}" bpmnElement="{lane_id}" isHorizontal="true">'
            f"{bounds(POOL_X + 30, y, POOL_W - 30, h)}</bpmndi:BPMNShape>"
        )
    for _, node_id, _, _ in nodes:
        x, y, w, h, label, marker = shapes[node_id]
        marker_attr = ' isMarkerVisible="true"' if marker else ""
        xml.append(
            f'    <bpmndi:BPMNShape id="S_{node_id}" bpmnElement="{node_id}"{marker_attr}>'
            f"{bounds(x, y, w, h)}{label_xml(label)}</bpmndi:BPMNShape>"
        )
    for flow_id, _, _, points, _, label in flows:
        xml.append(
            f'    <bpmndi:BPMNEdge id="E_{flow_id}" bpmnElement="{flow_id}">'
            f"{waypoints(points)}{label_xml(label)}</bpmndi:BPMNEdge>"
        )
    for obj in DOS:
        (icon_x, icon_y), note_box = obj[3], obj[4]
        xml.append(
            f'    <bpmndi:BPMNShape id="S_{obj[0]}" bpmnElement="{obj[0]}_ref">'
            f"{bounds(icon_x, icon_y, 28, 36)}</bpmndi:BPMNShape>"
        )
        xml.append(
            f'    <bpmndi:BPMNShape id="S_N_{obj[0]}" bpmnElement="N_{obj[0]}">'
            f"{bounds(*note_box)}</bpmndi:BPMNShape>"
        )
        left = note_box[0] < icon_x
        start_x = icon_x if left else icon_x + 28
        end_x = note_box[0] + note_box[2] if left else note_box[0]
        xml.append(
            f'    <bpmndi:BPMNEdge id="E_As_{obj[0]}" bpmnElement="As_{obj[0]}">'
            f'<di:waypoint x="{start_x}" y="{icon_y + 14}" />'
            f'<di:waypoint x="{end_x}" y="{icon_y + 14}" /></bpmndi:BPMNEdge>'
        )
        xml.append(
            f'    <bpmndi:BPMNEdge id="E_A_{obj[0]}" bpmnElement="A_{obj[0]}">'
            f"{waypoints(obj[5])}</bpmndi:BPMNEdge>"
        )
    for note_id, _, box, target, points in NOTES:
        xml.append(
            f'    <bpmndi:BPMNShape id="S_{note_id}" bpmnElement="{note_id}">'
            f"{bounds(*box)}</bpmndi:BPMNShape>"
        )
        if target:
            xml.append(
                f'    <bpmndi:BPMNEdge id="E_As_{note_id}" bpmnElement="As_{note_id}">'
                f"{waypoints(points[::-1])}</bpmndi:BPMNEdge>"
            )
    xml.append("  </bpmndi:BPMNPlane></bpmndi:BPMNDiagram>\n</bpmn:definitions>")
    return xml


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as handle:
        handle.write("\n".join(build()) + "\n")
