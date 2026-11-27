"""The deployment diagram model matches docker/compose.yaml (real repo files, no fixture).

Mutation tests run the same checks on edited copies and expect them to fail.
"""

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
MODEL = REPO / "handbook/docs/diagrams/d04-deployment/model.d2"
COMPOSE = REPO / "docker/compose.yaml"

KEY = r"[\w.-]+"
LABEL = r'"((?:[^"\\]|\\.)*)"'
LEAF = re.compile(rf"^\s*({KEY}):\s*{LABEL}\s*(?:\{{([^}}\n]*)\}})?\s*$")
OPENER = re.compile(rf"^\s*(?:{KEY}:\s*(?:{LABEL})?[^{{]*|\|)\{{\s*$")
# A leaf with one of these classes is a container node wherever it sits, except in the legend.
SERVICE_CLASSES = {"container", "db", "queue", "optional"}
TOKENS = re.compile(r"\bmem \d+M\b|no memory limit|\bports? \d+|no port")
# Started by a make target other than `make start`, so drawn dashed whatever its restart policy.
STARTED_ON_REQUEST = {"oltp-replayer"}


class Node:
    def __init__(self, name: str, label: str, cls: str, profile: str | None) -> None:
        self.name, self.label, self.cls, self.profile = name, label, cls, profile


def compose_services() -> dict[str, dict]:
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]


class Block:
    def __init__(self, label: str | None, profile: str | None, inside_profile: bool) -> None:
        self.label, self.profile, self.inside_profile = label, profile, inside_profile
        self.cls = ""
        self.children = 0


KNOWN_ATTR = re.compile(
    r"^\s*(?:class|label|width|height|grid-[\w-]+|[\w-]+-gap|style\.[\w.-]+):\s*[^{}]*$"
)


def allowed_attr(line: str) -> bool:
    """Known attributes only; a dashed outline must come from class optional, never from style."""
    return bool(KNOWN_ATTR.match(line)) and "stroke-dash" not in line


def parse_nodes(model: str) -> list[Node]:
    return parse_model(model)[0]


def parse_model(model: str) -> tuple[list[Node], list[str]]:
    """Every container node and the profile group around it.

    A group is a block whose label starts with `profile <name>`. Every labelled leaf inside such
    a group is a container, with or without `{...}`, on one line or several; its label must then
    carry the memory and port tokens (checked in `problems`). Leaves outside profile groups
    (title, note) are not containers unless their label carries those tokens or their class is a
    service class; the legend (blocks of class legendbox) is exempt.
    """
    found: list[Node] = []
    strays: list[str] = []
    stack: list[Block] = []

    def profile_of() -> str | None:
        return next((b.profile for b in reversed(stack) if b.profile), None)

    def add(label: str, cls: str, in_profile: bool) -> None:
        text = label.replace("\\n", "\n")
        legend = any(b.cls == "legendbox" for b in stack)
        drawn_as_service = cls in SERVICE_CLASSES and not legend
        if not (in_profile or drawn_as_service or TOKENS.search(text)):
            return
        first = re.match(r"[\w-]+", text.strip())
        found.append(Node(first.group(0) if first else "", text, cls, profile_of()))

    for line in model.splitlines():
        leaf = LEAF.match(line)
        if leaf:
            cls = re.search(r"class:\s*(\w+)", leaf.group(3) or "")
            if profile_of() is not None and "stroke-dash" in (leaf.group(3) or ""):
                strays.append(line.strip())
            if stack:
                stack[-1].children += 1
            add(leaf.group(2), cls.group(1) if cls else "", profile_of() is not None)
            continue
        if OPENER.match(line):
            opener = OPENER.match(line)
            assert opener
            label = opener.group(1)
            named = re.match(r"profile (\w+)", label or "")
            if stack:
                stack[-1].children += 1
            if label is None and profile_of() is not None:
                strays.append(line.strip())
            stack.append(Block(label, named.group(1) if named else None, profile_of() is not None))
        elif line.strip() == "}" and stack:
            block = stack.pop()
            if (
                block.label is not None
                and block.profile is None
                and block.inside_profile
                and block.cls != "group"
                and block.children == 0
            ):
                add(block.label, block.cls, True)
        elif stack:
            cls = re.match(r"\s*class:\s*(\w+)\s*$", line)
            if cls:
                stack[-1].cls = cls.group(1)
            elif profile_of() is not None and line.strip() and not allowed_attr(line):
                strays.append(line.strip())
    return found, strays


def memory_limit(service: dict) -> str | None:
    limits = ((service.get("deploy") or {}).get("resources") or {}).get("limits") or {}
    return limits.get("memory") or service.get("mem_limit")


def host_ports(service: dict) -> set[int]:
    ports = set()
    for item in service.get("ports") or []:
        parts = re.sub(r"\$\{[^}]*\}:", "", str(item)).split(":")
        ports.add(int(parts[-2] if len(parts) > 1 else parts[0]))
    return ports


def label_ports(label: str) -> set[int]:
    if "no port" in label:
        return set()
    match = re.search(r"\bports? (\d+(?:, ?\d+)*)", label)
    return {int(p) for p in re.findall(r"\d+", match.group(1))} if match else set()


def problems(model: str, services: dict[str, dict]) -> list[str]:
    found: list[str] = []
    nodes, strays = parse_model(model)
    found += [f"unrecognised line inside a profile group: {line!r}" for line in strays]
    counts: dict[str, int] = {}
    for node in nodes:
        counts[node.name] = counts.get(node.name, 0) + 1
    for name in sorted(set(services) - set(counts)):
        found.append(f"{name}: in compose, no node on the diagram")
    for name in sorted(set(counts) - set(services)):
        found.append(f"{name}: node on the diagram, not in compose")
    for name, count in counts.items():
        if count > 1:
            found.append(f"{name}: {count} nodes")
    for node in nodes:
        service = services.get(node.name)
        if service is None:
            continue
        if not TOKENS.search(node.label):
            found.append(f"{node.name}: label has no memory or port tokens: {node.label!r}")
        elif not re.search(r"\bports? \d+|no port", node.label):
            found.append(f"{node.name}: label has no port token: {node.label!r}")
        limit = memory_limit(service)
        if limit is None:
            if "no memory limit" not in node.label:
                found.append(f"{node.name}: compose has no limit, label {node.label!r}")
        elif re.findall(r"\bmem (\d+M)\b", node.label) != [limit]:
            found.append(f"{node.name}: compose {limit}, label {node.label!r}")
        if label_ports(node.label) != host_ports(service):
            found.append(f"{node.name}: ports {sorted(host_ports(service))}, {node.label!r}")
        dashed = service.get("restart") != "unless-stopped" or node.name in STARTED_ON_REQUEST
        if (node.cls == "optional") != dashed:
            found.append(f"{node.name}: restart={service.get('restart')!r}, class={node.cls!r}")
        # Every service, one-shot jobs of core included, is drawn inside its profile group.
        if node.profile is None or node.profile not in (service.get("profiles") or []):
            found.append(
                f"{node.name}: drawn in profile {node.profile!r}, compose {service.get('profiles')}"
            )
    return found


def test_real_diagram_matches_compose() -> None:
    assert problems(MODEL.read_text(encoding="utf-8"), compose_services()) == []


def test_extra_container_node_is_caught() -> None:
    model = MODEL.read_text(encoding="utf-8")
    anchor = next(line for line in model.splitlines() if re.match(r"\s*prom: ", line))
    ghost = '      ghost: "ghost\\nmem 64M\\nno port" {class: container}\n'
    mutated = model.replace(anchor, ghost + anchor, 1)
    assert mutated != model
    assert any("ghost" in p for p in problems(mutated, compose_services()))


def test_service_moved_to_a_foreign_profile_group_is_caught() -> None:
    lines = MODEL.read_text(encoding="utf-8").splitlines(keepends=True)
    trino = next(line for line in lines if re.match(r"\s*trino: ", line))
    superset = next(line for line in lines if re.match(r"\s*superset: ", line))
    lines.remove(trino)
    lines.insert(lines.index(superset), trino)
    found = problems("".join(lines), compose_services())
    assert any(p.startswith("trino: drawn in profile 'bi'") for p in found)


def test_service_removed_from_compose_is_caught() -> None:
    services = compose_services()
    del services["kafka-ui"]
    found = problems(MODEL.read_text(encoding="utf-8"), services)
    assert any(p.startswith("kafka-ui: node on the diagram, not in compose") for p in found)


def test_node_removed_from_diagram_is_caught() -> None:
    model = "\n".join(
        line
        for line in MODEL.read_text(encoding="utf-8").splitlines()
        if not re.match(r"\s*kui: ", line)
    )
    found = problems(model, compose_services())
    assert any(p.startswith("kafka-ui: in compose, no node") for p in found)


def mutate(old: str, new: str) -> str:
    model = MODEL.read_text(encoding="utf-8")
    assert old in model
    return model.replace(old, new, 1)


PROM = '      prom: "prometheus\\nmem 300M\\nport 9090" {class: container; width: 260; height: 100}'


def test_leaf_without_tokens_is_caught() -> None:
    ghost = '      ghost: "ghost-service" {class: container}\n'
    found = problems(mutate(PROM, ghost + PROM), compose_services())
    assert any("ghost-service" in p for p in found)


def test_leaf_without_braces_is_caught() -> None:
    ghost = '      ghost: "ghost\\nmem 64M\\nno port"\n'
    found = problems(mutate(PROM, ghost + PROM), compose_services())
    assert any(p.startswith("ghost: node on the diagram") for p in found)


def test_multiline_leaf_is_still_a_node_and_is_checked() -> None:
    block = '      prom: "prometheus\\nmem 301M\\nport 9090" {\n        class: container\n      }'
    found = problems(mutate(PROM, block), compose_services())
    assert any(p.startswith("prometheus: compose 300M") for p in found)
    assert not any("no node" in p for p in found)


def test_label_without_port_token_is_caught() -> None:
    found = problems(mutate("\\nport 8085", "\\nweb UI"), compose_services())
    assert any(p.startswith("kafka-ui:") for p in found)


def inside(model_line_before: str, line: str) -> str:
    return mutate(model_line_before, line + "\n" + model_line_before)


def stray_found(line: str) -> bool:
    found = problems(inside(PROM, line), compose_services())
    return any("unrecognised line" in p for p in found)


def test_unquoted_label_with_braces_is_caught() -> None:
    assert stray_found("      ghost: ghost-service {class: container}")


def test_label_less_node_is_caught() -> None:
    assert stray_found("      ghost: {class: container}")


def test_bare_key_is_caught() -> None:
    assert stray_found("      ghost")


def test_unquoted_label_without_braces_is_caught() -> None:
    assert stray_found("      ghost: ghost service")


def test_unlabelled_block_is_caught() -> None:
    assert stray_found("      ghost: ghost {\n        class: container\n      }")


def test_known_attributes_inside_a_group_are_not_strays() -> None:
    text = MODEL.read_text(encoding="utf-8")
    assert "unrecognised line" not in "\n".join(problems(text, compose_services()))


def test_container_class_leaf_outside_any_group_is_caught() -> None:
    model = MODEL.read_text(encoding="utf-8")
    ghost = '  ghost: "ghost-service" {class: container}\n'
    anchor = '  profiles: "" {'
    found = problems(model.replace(anchor, ghost + anchor, 1), compose_services())
    assert any(p.startswith("ghost-service: node on the diagram, not in compose") for p in found)


def test_container_class_leaf_in_the_legend_is_exempt() -> None:
    model = MODEL.read_text(encoding="utf-8")
    ghost = '    ghost: "ghost-service" {class: container; width: 10; height: 10}\n'
    anchor = next(line for line in model.splitlines() if re.match(r"\s*k1: ", line)) + "\n"
    mutated = model.replace(anchor, ghost + anchor, 1)
    assert mutated != model
    assert problems(mutated, compose_services()) == []


def test_inline_stroke_dash_inside_a_profile_group_is_caught() -> None:
    inline = PROM.replace("{class: container;", "{class: container; style.stroke-dash: 4;")
    assert any("unrecognised line" in p for p in problems(mutate(PROM, inline), compose_services()))
    block = (
        '      prom: "prometheus\\nmem 300M\\nport 9090" {\n'
        "        class: container\n        style.stroke-dash: 4\n      }"
    )
    assert any("unrecognised line" in p for p in problems(mutate(PROM, block), compose_services()))
