#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Convert OrCAD/PST netlist exports into deterministic JSON graph data."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

ENCODINGS = ("utf-8-sig", "utf-8", "gbk", "latin-1")
EXPECTED_FILES = ("pstxnet.dat", "pstxprt.dat", "pstchip.dat", "netlist.log")
DEFAULT_SEED_PATTERNS = (
    r"(^|[^A-Z0-9])STO[A-Z0-9_]*",
    r"(^|[^A-Z0-9])SF_[A-Z0-9_]*",
    r"(^|[^A-Z0-9])SAFE[A-Z0-9_]*",
    r"(^|[^A-Z0-9])P24S($|[^A-Z0-9])",
    r"(^|[^A-Z0-9])COM($|[^A-Z0-9])",
    r"(^|[^A-Z0-9])GATE[A-Z0-9_]*",
    r"(^|[^A-Z0-9])PWM[A-Z0-9_]*",
    r"(^|[^A-Z0-9])BUF[A-Z0-9_]*",
    r"(^|[^A-Z0-9])TEST[A-Z0-9_]*|[A-Z0-9_]*_TEST",
    r"(^|[^A-Z0-9])DIAG[A-Z0-9_]*",
    r"(^|[^A-Z0-9])MCU[A-Z0-9_]*|SF_MCU[A-Z0-9_]*",
    r"(^|[^A-Z0-9])RST[A-Z0-9_]*|RESET",
    r"(^|[^A-Z0-9])EN($|[^A-Z0-9])|ENABLE",
    r"(^|[^A-Z0-9])OE($|[^A-Z0-9])|OUTPUT_ENABLE",
    r"(^|[^A-Z0-9])FLT[A-Z0-9_]*|FAULT",
    r"(^|[^A-Z0-9])BK[A-Z0-9_]*|BRAKE",
    r"CONNECTOR",
    r"OPTO|OPTICAL",
    r"ISOLATOR",
    r"(^|[^A-Z0-9])74XXX|LOGIC",
    r"BUFFER",
    r"COMPARATOR",
    r"TRANSISTOR",
    r"FUSE",
    r"TVS",
    r"DRIVER",
    r"CPLD",
    r"GROUND",
)

PROPERTY_RE = re.compile(r"([A-Za-z0-9_]+)='([^']*)'")
QUOTED_RE = re.compile(r"'([^']*)'")
PART_NAME_RE = re.compile(r"^\s*(\S+)\s+'([^']+)'\s*:?;?\s*$")
PRIMITIVE_RE = re.compile(r"^\s*primitive\s+'([^']+)'\s*;\s*$", re.IGNORECASE)
PIN_LABEL_RE = re.compile(r"^\s*'([^']+)'\s*:\s*;?\s*$")
LOG_RE = re.compile(r"^#(?P<number>\d+)\s+(?P<level>[A-Z]+)\((?P<code>[^)]+)\):\s*(?P<message>.*)$")
REF_RE = re.compile(r"\b[A-Z]{1,6}\d+[A-Z]?(?:\.\d+)?\b")
NET_IN_LOG_RE = re.compile(r'net\s+"([^"]+)"', re.IGNORECASE)


class PstNetlistParseError(Exception):
    """Base error for PST netlist parsing."""


def read_text(path: Path) -> tuple[str, str]:
    """Read a file using common EDA export encodings.

    Parameters
    ----------
    path : Path
        File to read.

    Returns
    -------
    tuple[str, str]
        Decoded text and encoding name.
    """
    try:
        data = path.read_bytes()
    except OSError as error:
        raise PstNetlistParseError(f"Cannot read {path}: {error}") from error

    for encoding_name in ENCODINGS:
        try:
            return data.decode(encoding_name), encoding_name
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1", errors="replace"), "latin-1?"


def first_quoted(line: str) -> str | None:
    """Return the first single-quoted token from a line."""
    match = QUOTED_RE.search(line)
    if match:
        return match.group(1)
    return None


def extract_properties(line: str) -> dict[str, str]:
    """Return PST key-value properties from a line."""
    return {match.group(1): match.group(2) for match in PROPERTY_RE.finditer(line)}


def natural_key(value: str | None) -> list[Any]:
    """Return a stable human-friendly sort key."""
    if value is None:
        return [""]
    parts = re.split(r"(\d+)", str(value))
    return [int(part) if part.isdigit() else part.upper() for part in parts]


def extract_design_page(raw_path: str | None) -> str | None:
    """Extract a schematic page token from a PST instance path."""
    if not raw_path:
        return None
    match = re.search(r"SCHEMATIC\(([^)]+)\)", raw_path, flags=re.IGNORECASE)
    if match:
        return match.group(1)
    return None


def extract_page_marker(path_value: str | None) -> str | None:
    """Extract a page marker such as page8 from a PST P_PATH value."""
    if not path_value:
        return None
    match = re.search(r":(page\d+)_", path_value, flags=re.IGNORECASE)
    if match:
        return match.group(1)
    return None


def extract_library_path(raw_path: str | None) -> str | None:
    """Extract the library path segment from a PST instance path."""
    if not raw_path or "@" not in raw_path:
        return None
    segment = raw_path.rsplit("@", maxsplit=1)[-1]
    return segment.strip("':; ") or None


def parse_node_name(raw_node: str) -> tuple[str, str | None]:
    """Split a NODE_NAME value into component reference and pin token."""
    parts = raw_node.strip().split(maxsplit=1)
    if not parts:
        return "", None
    if len(parts) == 1:
        return parts[0], None
    return parts[0], parts[1]


def build_pin_id(component_ref: str, pin_name: str | None) -> str:
    """Build a stable component-pin graph node ID."""
    safe_pin = re.sub(r"[^A-Za-z0-9_]+", "_", pin_name or "UNKNOWN_PIN").strip("_")
    return f"pin:{component_ref}:{safe_pin or 'UNKNOWN_PIN'}"


def parse_pstxnet(path: Path | None) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Parse expanded net connectivity from pstxnet.dat."""
    if path is None or not path.is_file():
        return {}, {"status": "missing", "path": str(path) if path else None}

    text, encoding_name = read_text(path)
    nets: dict[str, dict[str, Any]] = {}
    current_net: dict[str, Any] | None = None
    current_node: dict[str, Any] | None = None
    waiting_for_net_name = False

    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped == "NET_NAME":
            current_net = None
            current_node = None
            waiting_for_net_name = True
            continue

        if waiting_for_net_name:
            net_name = first_quoted(stripped)
            if net_name is None:
                continue
            current_net = nets.setdefault(
                net_name,
                {"name": net_name, "properties": {}, "nodes": [], "source_lines": []},
            )
            current_net["source_lines"].append(line_number)
            waiting_for_net_name = False
            continue

        if current_net is None:
            continue

        if stripped.startswith("NODE_NAME"):
            raw_node = stripped.removeprefix("NODE_NAME").strip()
            component_ref, pin_name = parse_node_name(raw_node)
            current_node = {
                "component": component_ref,
                "pin": pin_name,
                "raw_node": raw_node,
                "pin_label": None,
                "instance_path": None,
                "library_path": None,
                "design_page": None,
                "source_line": line_number,
            }
            current_net["nodes"].append(current_node)
            continue

        if stripped.startswith("'@") and current_node is not None:
            instance_path = first_quoted(stripped) or stripped.strip("':; ")
            current_node["instance_path"] = instance_path
            current_node["library_path"] = extract_library_path(instance_path)
            current_node["design_page"] = extract_design_page(instance_path)
            continue

        if current_node is not None and stripped.startswith("'"):
            current_node["pin_label"] = first_quoted(stripped)
            continue

        properties = extract_properties(stripped)
        if properties:
            current_net["properties"].update(properties)

    metadata = {"status": "parsed", "path": str(path), "encoding": encoding_name, "net_count": len(nets)}
    return nets, metadata


def parse_pstxprt(path: Path | None) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Parse expanded component instances from pstxprt.dat."""
    if path is None or not path.is_file():
        return {}, {"status": "missing", "path": str(path) if path else None}

    text, encoding_name = read_text(path)
    components: dict[str, dict[str, Any]] = {}
    current_ref: str | None = None
    current_instance: dict[str, Any] | None = None
    waiting_for_part_name = False

    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped == "PART_NAME":
            waiting_for_part_name = True
            current_instance = None
            continue

        if waiting_for_part_name:
            match = PART_NAME_RE.match(line)
            if not match:
                continue
            current_ref = match.group(1)
            library_primitive = match.group(2)
            components[current_ref] = {
                "ref": current_ref,
                "part_name": library_primitive,
                "library_primitive": library_primitive,
                "instances": [],
                "pages": [],
                "coordinates": [],
                "source_line": line_number,
            }
            waiting_for_part_name = False
            continue

        if current_ref is None:
            continue

        if stripped.startswith("SECTION_NUMBER"):
            current_instance = None
            continue

        if stripped.startswith("'@"):
            instance_path = first_quoted(stripped) or stripped.strip("':; ")
            current_instance = {
                "instance_path": instance_path,
                "design_page": extract_design_page(instance_path),
                "c_path": None,
                "p_path": None,
                "page_marker": None,
                "xy": None,
                "section": None,
                "source_line": line_number,
            }
            components[current_ref]["instances"].append(current_instance)
            continue

        if current_instance is None:
            continue

        properties = extract_properties(stripped)
        if "C_PATH" in properties:
            current_instance["c_path"] = properties["C_PATH"]
        if "P_PATH" in properties:
            current_instance["p_path"] = properties["P_PATH"]
            current_instance["page_marker"] = extract_page_marker(properties["P_PATH"])
        if "XY" in properties:
            current_instance["xy"] = properties["XY"]
            components[current_ref]["coordinates"].append(properties["XY"])
        if "SECTION" in properties:
            current_instance["section"] = properties["SECTION"]

    for component in components.values():
        page_values = []
        for instance in component["instances"]:
            page_values.extend(value for value in (instance.get("design_page"), instance.get("page_marker")) if value)
        component["pages"] = sorted(set(page_values), key=natural_key)
        component["coordinates"] = sorted(set(component["coordinates"]), key=natural_key)

    metadata = {"status": "parsed", "path": str(path), "encoding": encoding_name, "component_count": len(components)}
    return components, metadata


def parse_pstchip(path: Path | None) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Parse library primitive data from pstchip.dat."""
    if path is None or not path.is_file():
        return {}, {"status": "missing", "path": str(path) if path else None}

    text, encoding_name = read_text(path)
    primitives: dict[str, dict[str, Any]] = {}
    current_primitive: dict[str, Any] | None = None
    current_pin: dict[str, Any] | None = None
    section_name: str | None = None

    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        primitive_match = PRIMITIVE_RE.match(line)
        if primitive_match:
            primitive_name = primitive_match.group(1)
            current_primitive = {"name": primitive_name, "pins": {}, "body": {}, "source_line": line_number}
            primitives[primitive_name] = current_primitive
            current_pin = None
            section_name = None
            continue

        if current_primitive is None:
            continue

        if stripped == "pin":
            section_name = "pin"
            current_pin = None
            continue
        if stripped == "body":
            section_name = "body"
            current_pin = None
            continue
        if stripped in {"end_pin;", "end_body;", "end_primitive;"}:
            if stripped == "end_primitive;":
                current_primitive = None
            current_pin = None
            section_name = None
            continue

        if section_name == "pin":
            pin_match = PIN_LABEL_RE.match(line)
            if pin_match:
                pin_label = pin_match.group(1)
                current_pin = {"label": pin_label, "properties": {}}
                current_primitive["pins"][pin_label] = current_pin
                continue
            if current_pin is not None:
                current_pin["properties"].update(extract_properties(stripped))
            continue

        if section_name == "body":
            current_primitive["body"].update(extract_properties(stripped))

    metadata = {"status": "parsed", "path": str(path), "encoding": encoding_name, "primitive_count": len(primitives)}
    return primitives, metadata


def parse_netlist_log(path: Path | None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Parse warnings and informational messages from netlist.log."""
    if path is None or not path.is_file():
        return [], {"status": "missing", "path": str(path) if path else None}

    text, encoding_name = read_text(path)
    messages = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        match = LOG_RE.match(line.strip())
        if not match:
            continue
        message = match.group("message")
        messages.append(
            {
                "number": int(match.group("number")),
                "level": match.group("level"),
                "code": match.group("code"),
                "message": message,
                "component_refs": sorted(set(REF_RE.findall(message)), key=natural_key),
                "nets": sorted(set(NET_IN_LOG_RE.findall(message)), key=natural_key),
                "source_line": line_number,
            }
        )

    metadata = {"status": "parsed", "path": str(path), "encoding": encoding_name, "message_count": len(messages)}
    return messages, metadata


def infer_component_category(component: dict[str, Any]) -> str:
    """Infer a coarse safety-analysis component category."""
    text_values = [
        component.get("ref", ""),
        component.get("part_name", ""),
        component.get("library_primitive", ""),
        component.get("library_body", {}).get("PART_NAME", ""),
        component.get("library_body", {}).get("VALUE", ""),
    ]
    for component_pin in component.get("pins", []):
        text_values.extend(
            [component_pin.get("pin_label") or "", component_pin.get("library_path") or "", " ".join(component_pin.get("nets", []))]
        )
    search_text = " ".join(text_values).upper()
    category_rules = (
        ("external_interface", ("CONNECTOR", "CN")),
        ("isolation", ("OPTO", "OPTICAL", "ISOLATOR", "PHOTO")),
        ("logic", ("74XXX", "LOGIC", "74HC", "74LVC", "1G08", "2G08", "1G32", "2G32", "NAND", "XOR")),
        ("buffer", ("BUF", "BUFFER", "2G17", "1G17", "OE")),
        ("gate_driver_interface", ("GATE", "DRIVER", "IGBT")),
        ("mcu_or_programmable_logic", ("MCU", "RZT", "CPLD", "SLG", "FPGA")),
        ("protection", ("FUSE", "TVS", "PROTECTION")),
        ("discrete", ("TRANSISTOR", "DIODE", "MOS", "BJT")),
        ("passive", ("RESISTOR", "CAPACITOR", "INDUCTOR", "RES", "CAP")),
    )
    for category_name, tokens in category_rules:
        if any(token in search_text for token in tokens):
            return category_name
    return "unknown"


def merge_component_sources(
    nets: dict[str, dict[str, Any]],
    part_components: dict[str, dict[str, Any]],
    primitives: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Merge connectivity, part-list, and library data by component reference."""
    components = {component_ref: dict(component_data) for component_ref, component_data in part_components.items()}
    component_pins: dict[str, dict[str, Any]] = {}

    for net_name, net_data in nets.items():
        for net_node in net_data["nodes"]:
            component_ref = net_node.get("component") or "UNKNOWN"
            component = components.setdefault(
                component_ref,
                {
                    "ref": component_ref,
                    "part_name": None,
                    "library_primitive": None,
                    "instances": [],
                    "pages": [],
                    "coordinates": [],
                    "source_line": None,
                },
            )
            pin_name = net_node.get("pin") or "UNKNOWN_PIN"
            pin_id = build_pin_id(component_ref, pin_name)
            component_pin = component_pins.setdefault(
                pin_id,
                {
                    "id": pin_id,
                    "component": component_ref,
                    "pin": pin_name,
                    "pin_label": net_node.get("pin_label"),
                    "nets": [],
                    "library_path": net_node.get("library_path"),
                    "design_pages": [],
                    "source_lines": [],
                },
            )
            component_pin["nets"].append(net_name)
            if net_node.get("design_page"):
                component_pin["design_pages"].append(net_node["design_page"])
            if net_node.get("source_line"):
                component_pin["source_lines"].append(net_node["source_line"])
            component.setdefault("pins", [])

    for component in components.values():
        library_primitive = component.get("library_primitive") or component.get("part_name")
        primitive = primitives.get(library_primitive) if library_primitive else None
        component["library_body"] = primitive.get("body", {}) if primitive else {}
        component["library_pins"] = primitive.get("pins", {}) if primitive else {}
        component["pins"] = []

    for component_pin in component_pins.values():
        component_pin["nets"] = sorted(set(component_pin["nets"]), key=natural_key)
        component_pin["design_pages"] = sorted(set(component_pin["design_pages"]), key=natural_key)
        component_pin["source_lines"] = sorted(set(component_pin["source_lines"]))
        components[component_pin["component"]]["pins"].append(component_pin)

    for component in components.values():
        component["pins"] = sorted(component["pins"], key=lambda item: natural_key(item["pin"]))
        component["category"] = infer_component_category(component)

    sorted_components = dict(sorted(components.items(), key=lambda item: natural_key(item[0])))
    sorted_pins = sorted(component_pins.values(), key=lambda item: natural_key(item["id"]))
    return sorted_components, sorted_pins


def build_graph(
    nets: dict[str, dict[str, Any]], components: dict[str, dict[str, Any]], component_pins: list[dict[str, Any]]
) -> dict[str, Any]:
    """Build graph nodes and edges from merged netlist data."""
    graph_nodes: dict[str, dict[str, Any]] = {}
    edge_keys: set[tuple[str, str, str]] = set()

    for net_name, net_data in sorted(nets.items(), key=lambda item: natural_key(item[0])):
        net_id = f"net:{net_name}"
        graph_nodes[net_id] = {
            "id": net_id,
            "type": "net",
            "label": net_name,
            "properties": net_data.get("properties", {}),
            "degree": len(net_data.get("nodes", [])),
        }
        for net_node in net_data.get("nodes", []):
            component_ref = net_node.get("component") or "UNKNOWN"
            pin_name = net_node.get("pin") or "UNKNOWN_PIN"
            pin_id = build_pin_id(component_ref, pin_name)
            component_id = f"component:{component_ref}"
            edge_keys.add((net_id, pin_id, "connects"))
            edge_keys.add((component_id, pin_id, "has_pin"))

    for component_ref, component in components.items():
        graph_nodes[f"component:{component_ref}"] = {
            "id": f"component:{component_ref}",
            "type": "component",
            "label": component_ref,
            "category": component.get("category", "unknown"),
            "part_name": component.get("part_name"),
            "pages": component.get("pages", []),
        }

    for component_pin in component_pins:
        graph_nodes[component_pin["id"]] = {
            "id": component_pin["id"],
            "type": "component_pin",
            "label": f"{component_pin['component']} {component_pin['pin']}",
            "component": component_pin["component"],
            "pin": component_pin["pin"],
            "pin_label": component_pin.get("pin_label"),
            "nets": component_pin.get("nets", []),
        }

    edges = [
        {"source": source, "target": target, "type": edge_type}
        for source, target, edge_type in sorted(edge_keys, key=lambda item: (natural_key(item[0]), natural_key(item[1]), item[2]))
    ]
    return {"nodes": sorted(graph_nodes.values(), key=lambda item: natural_key(item["id"])), "edges": edges}


def compile_seed_patterns(seed_patterns: list[str]) -> list[re.Pattern[str]]:
    """Compile safety seed patterns using case-insensitive regex matching."""
    compiled_patterns = []
    for pattern in seed_patterns:
        try:
            compiled_patterns.append(re.compile(pattern, flags=re.IGNORECASE))
        except re.error:
            compiled_patterns.append(re.compile(re.escape(pattern), flags=re.IGNORECASE))
    return compiled_patterns


def matched_patterns(patterns: list[re.Pattern[str]], text_values: list[str]) -> list[str]:
    """Return seed pattern strings that match at least one text value."""
    joined_text = " ".join(value for value in text_values if value)
    return sorted({pattern.pattern for pattern in patterns if pattern.search(joined_text)}, key=natural_key)


def find_safety_seed_matches(
    nets: dict[str, dict[str, Any]],
    components: dict[str, dict[str, Any]],
    log_messages: list[dict[str, Any]],
    seed_patterns: list[str],
) -> dict[str, Any]:
    """Find safety-relevant seed matches in nets, components, and log messages."""
    patterns = compile_seed_patterns(seed_patterns)
    matched_nets = []
    matched_components = []
    matched_logs = []

    for net_name, net_data in sorted(nets.items(), key=lambda item: natural_key(item[0])):
        text_values = [net_name, " ".join(net_data.get("properties", {}).values())]
        for net_node in net_data.get("nodes", []):
            text_values.extend([net_node.get("pin") or "", net_node.get("pin_label") or ""])
        hits = matched_patterns(patterns, text_values)
        if hits:
            matched_nets.append({"id": f"net:{net_name}", "name": net_name, "matched_patterns": hits})

    for component_ref, component in components.items():
        text_values = [
            component_ref,
            component.get("part_name") or "",
            component.get("library_primitive") or "",
            component.get("category") or "",
            " ".join(str(value) for value in component.get("library_body", {}).values()),
        ]
        for component_pin in component.get("pins", []):
            text_values.extend(
                [" ".join(component_pin.get("nets", [])), component_pin.get("pin_label") or "", component_pin.get("library_path") or ""]
            )
        hits = matched_patterns(patterns, text_values)
        if hits:
            matched_components.append(
                {"id": f"component:{component_ref}", "ref": component_ref, "category": component.get("category"), "matched_patterns": hits}
            )

    for log_message in log_messages:
        text_values = [log_message.get("message", ""), " ".join(log_message.get("nets", []))]
        hits = matched_patterns(patterns, text_values)
        if hits:
            matched_logs.append(
                {
                    "number": log_message.get("number"),
                    "level": log_message.get("level"),
                    "code": log_message.get("code"),
                    "message": log_message.get("message"),
                    "matched_patterns": hits,
                }
            )

    return {
        "patterns": seed_patterns,
        "matched_nets": matched_nets,
        "matched_components": matched_components,
        "matched_log_messages": matched_logs,
    }


def build_seed_subgraph(graph: dict[str, Any], safety_seed_matches: dict[str, Any], max_hop: int) -> dict[str, Any]:
    """Build an undirected N-hop subgraph around matched seed nodes."""
    graph_nodes = {node["id"]: node for node in graph["nodes"]}
    adjacency: dict[str, set[str]] = defaultdict(set)

    for edge in graph["edges"]:
        source = edge["source"]
        target = edge["target"]
        adjacency[source].add(target)
        adjacency[target].add(source)

    start_nodes = {
        item["id"]
        for group_name in ("matched_nets", "matched_components")
        for item in safety_seed_matches.get(group_name, [])
        if item.get("id") in graph_nodes
    }
    visited_depth: dict[str, int] = {}
    queue: deque[tuple[str, int]] = deque()
    for node_id in sorted(start_nodes, key=natural_key):
        visited_depth[node_id] = 0
        queue.append((node_id, 0))

    while queue:
        current_node_id, current_depth = queue.popleft()
        if current_depth >= max_hop:
            continue
        for neighbor_id in sorted(adjacency[current_node_id], key=natural_key):
            if neighbor_id in visited_depth:
                continue
            visited_depth[neighbor_id] = current_depth + 1
            queue.append((neighbor_id, current_depth + 1))

    selected_nodes = set(visited_depth)
    selected_edges = [edge for edge in graph["edges"] if edge["source"] in selected_nodes and edge["target"] in selected_nodes]
    return {
        "max_hop": max_hop,
        "seed_node_count": len(start_nodes),
        "nodes": [dict(graph_nodes[node_id], seed_depth=visited_depth[node_id]) for node_id in sorted(selected_nodes, key=natural_key)],
        "edges": selected_edges,
    }


def find_input_files(input_path: Path) -> dict[str, Path | None]:
    """Resolve expected PST input files from a folder or file path."""
    base_dir = input_path.parent if input_path.is_file() else input_path
    return {file_name: base_dir / file_name if (base_dir / file_name).is_file() else None for file_name in EXPECTED_FILES}


def build_output(
    input_path: Path,
    input_files: dict[str, Path | None],
    max_hop: int,
    seed_patterns: list[str],
    include_seed_subgraph: bool,
) -> dict[str, Any]:
    """Build the complete JSON document."""
    nets, net_metadata = parse_pstxnet(input_files.get("pstxnet.dat"))
    part_components, part_metadata = parse_pstxprt(input_files.get("pstxprt.dat"))
    primitives, primitive_metadata = parse_pstchip(input_files.get("pstchip.dat"))
    log_messages, log_metadata = parse_netlist_log(input_files.get("netlist.log"))
    components, component_pins = merge_component_sources(nets, part_components, primitives)
    graph = build_graph(nets, components, component_pins)
    safety_seed_matches = find_safety_seed_matches(nets, components, log_messages, seed_patterns)
    seed_subgraph = build_seed_subgraph(graph, safety_seed_matches, max_hop) if include_seed_subgraph else None
    missing_files = sorted(file_name for file_name, file_path in input_files.items() if file_path is None)

    return {
        "schema_version": "1.0",
        "generator": "parse_orcad_pst_netlist.py",
        "source": {
            "input": str(input_path),
            "files": {file_name: str(file_path) if file_path else None for file_name, file_path in input_files.items()},
            "missing_files": missing_files,
            "metadata": {
                "pstxnet.dat": net_metadata,
                "pstxprt.dat": part_metadata,
                "pstchip.dat": primitive_metadata,
                "netlist.log": log_metadata,
            },
        },
        "stats": {
            "net_count": len(nets),
            "component_count": len(components),
            "component_pin_count": len(component_pins),
            "graph_node_count": len(graph["nodes"]),
            "graph_edge_count": len(graph["edges"]),
            "warning_count": len(log_messages),
            "matched_seed_net_count": len(safety_seed_matches["matched_nets"]),
            "matched_seed_component_count": len(safety_seed_matches["matched_components"]),
            "matched_seed_log_count": len(safety_seed_matches["matched_log_messages"]),
        },
        "nets": [nets[net_name] for net_name in sorted(nets, key=natural_key)],
        "components": [components[component_ref] for component_ref in sorted(components, key=natural_key)],
        "component_pins": component_pins,
        "graph": graph,
        "warnings": log_messages,
        "safety_seed_matches": safety_seed_matches,
        "seed_subgraph": seed_subgraph,
    }


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Convert OrCAD/PST netlist exports into deterministic JSON graph data.")
    parser.add_argument("input", type=Path, help="PST netlist folder, or any file inside that folder")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Output JSON path. Default: <input-folder>/pst_netlist_graph.json",
    )
    parser.add_argument("--max-hop", type=int, default=2, help="N-hop depth for the safety seed subgraph")
    parser.add_argument("--seed", action="append", default=[], help="Additional safety seed regex. Can be repeated")
    parser.add_argument("--no-seed-subgraph", action="store_true", help="Skip N-hop seed subgraph generation")
    parser.add_argument("--compact", action="store_true", help="Write compact JSON without indentation")
    parser.add_argument("--fail-on-missing", action="store_true", help="Return a non-zero status if expected PST files are missing")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the command-line parser."""
    args = parse_args(argv)
    input_path = args.input.resolve()
    if not input_path.exists():
        sys.stderr.write(f"Input path does not exist: {input_path}\n")
        return 2

    input_files = find_input_files(input_path)
    missing_files = sorted(file_name for file_name, file_path in input_files.items() if file_path is None)
    if args.fail_on_missing and missing_files:
        sys.stderr.write(f"Missing expected PST files: {', '.join(missing_files)}\n")
        return 3
    if input_files.get("pstxnet.dat") is None:
        sys.stderr.write("Missing required connectivity file: pstxnet.dat\n")
        return 4

    seed_patterns = list(DEFAULT_SEED_PATTERNS) + list(args.seed)
    output = build_output(
        input_path=input_path,
        input_files=input_files,
        max_hop=max(args.max_hop, 0),
        seed_patterns=seed_patterns,
        include_seed_subgraph=not args.no_seed_subgraph,
    )

    output_path = args.output
    if output_path is None:
        output_dir = input_path.parent if input_path.is_file() else input_path
        output_path = output_dir / "pst_netlist_graph.json"
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8", newline="\n") as output_file:
        if args.compact:
            json.dump(output, output_file, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        else:
            json.dump(output, output_file, ensure_ascii=False, indent=2, sort_keys=True)
            output_file.write("\n")

    stats = output["stats"]
    sys.stdout.write(
        "Wrote {path} | nets={nets} components={components} pins={pins} edges={edges} seed_nets={seed_nets}\n".format(
            path=output_path,
            nets=stats["net_count"],
            components=stats["component_count"],
            pins=stats["component_pin_count"],
            edges=stats["graph_edge_count"],
            seed_nets=stats["matched_seed_net_count"],
        )
    )
    if missing_files:
        sys.stdout.write("Missing optional files: {0}\n".format(", ".join(missing_files)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())