"""Translate frontend network graphs into the simulation service state format."""

from __future__ import annotations

import ipaddress
import re
from typing import Any

from src.simulation.NW_Structure import NW_Node, NW_Sec_Device
from src.simulation.Simulation_Service import Simulation_Service

VALID_DEVICE_TYPES = {"PC", "Laptop", "Cell Phone", "Mobile", "Router", "Switch", "Server"}
DEVICE_TYPE_ALIASES = {"Cell Phone": "Mobile"}
VALID_CONNECTION_TYPES = {"TCP", "UDP"}
DEFAULT_IP_PREFIX = ipaddress.ip_address("10.0.0.0")


def _number(value: Any, field: str, *, integer: bool = False) -> int | float:
    if value is None or value == "":
        return 0 if integer else 0.0
    try:
        parsed = int(value) if integer else float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a number") from exc
    if parsed < 0:
        raise ValueError(f"{field} must be non-negative")
    return parsed


def _ip(value: Any, fallback_index: int) -> list[int]:
    raw = value or str(DEFAULT_IP_PREFIX + fallback_index)
    try:
        parsed = ipaddress.ip_address(str(raw))
    except ValueError as exc:
        raise ValueError(f"device_ip must be a valid IPv4 address: {raw}") from exc
    if parsed.version != 4:
        raise ValueError("device_ip must be an IPv4 address")
    return list(parsed.packed)


def _safe_identifier(value: Any, fallback: str) -> str:
    identifier = str(value or fallback)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", identifier):
        raise ValueError(f"identifier contains unsupported characters: {identifier}")
    return identifier


def build_simulation(topology, sim_id=1):
    """Build a Simulation_Service from a normalized topology."""
    sim = Simulation_Service(sim_id)
    ips = {n["id"]: [int(b) for b in n["device_ip"].split(".")] for n in topology["nodes"]}
    nodes = {}
    for n in topology["nodes"]:
        nodes[n["id"]] = NW_Node(n["device_type"], list(ips[n["id"]]), float(n["base_sec_level"]),
                                 float(n["risk_level"]), connections=[])
        sim.create_node(nodes[n["id"]])
    for e in topology["edges"]:
        nodes[e["source"]].add_connection(list(ips[e["target"]]), e["cost"], e["bandwidth"],
                                          e["connection_type"], e["source_port"])
    return sim

def normalize_topology(topology: dict[str, Any] | None) -> dict[str, list[dict[str, Any]]]:
    """Validate and normalize Cytoscape JSON into a simulation-ready graph."""
    if not isinstance(topology, dict):
        raise ValueError("topology must be an object containing nodes and edges")

    raw_nodes = topology.get("nodes", [])
    raw_edges = topology.get("edges", [])
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        raise ValueError("topology.nodes and topology.edges must be arrays")

    nodes: list[dict[str, Any]] = []
    node_ids: set[str] = set()
    for index, raw in enumerate(raw_nodes, start=1):
        data = raw.get("data", raw) if isinstance(raw, dict) else {}
        node_id = _safe_identifier(data.get("id"), f"n{index}")
        if node_id in node_ids:
            raise ValueError(f"duplicate node id: {node_id}")
        node_ids.add(node_id)
        device_type = data.get("device_type", "PC")
        if device_type not in VALID_DEVICE_TYPES:
            raise ValueError(f"unsupported device_type: {device_type}")
        simulation_device_type = DEVICE_TYPE_ALIASES.get(device_type, device_type)
        device_ip = _ip(data.get("device_ip"), index)
        nodes.append({
            "id": node_id,
            "label": str(data.get("label") or f"{device_type} {index}"),
            "device_type": simulation_device_type,
            "device_ip": ".".join(map(str, device_ip)),
            "base_sec_level": _number(data.get("base_sec_level"), "base_sec_level"),
            "risk_level": _number(data.get("risk_level"), "risk_level"),
        })
    used_ports: dict[str, set[int]] = {}      # <-- the declaration goes here
    edges: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_edges, start=1):
        data = raw.get("data", raw) if isinstance(raw, dict) else {}
        source = _safe_identifier(data.get("source"), "")
        target = _safe_identifier(data.get("target"), "")
        if source not in node_ids or target not in node_ids:
            raise ValueError(f"edge {index} references an unknown node")
        connection_type = str(data.get("connection_type") or "TCP").upper()
        if connection_type not in VALID_CONNECTION_TYPES:
            raise ValueError(f"unsupported connection_type: {connection_type}")
        source_port = data.get("source_port")
        ports = used_ports.setdefault(source, set())
        if source_port in (None, "", 0, "0"): #the frontend sends 0 when it is not set
            source_port = 10000 + index
            while source_port in ports:
                source_port += 1
        else:
            source_port = int(_number(source_port, "source_port", integer=True))
            if source_port in ports:
                raise ValueError(
                    f"edge {index} reuses source_port {source_port}, already used by another connection from {source}"
                )
        ports.add(source_port)
        edges.append({
            "id": _safe_identifier(data.get("id"), f"e{index}"),
            "source": source,
            "target": target,
            "cost": _number(data.get("cost"), "cost", integer=True),
            "bandwidth": _number(data.get("bandwidth"), "bandwidth", integer=True),
            "connection_type": connection_type,
            "source_port": int(_number(source_port, "source_port", integer=True)),
        })

    return {"nodes": nodes, "edges": edges}

def sim_to_json(sim) -> dict[str, Any]:
    """
    Serialize a Simulation_Service into the JSON-style state format used by
    Simulation_Service.state_str_to_JSON (sim_id / sim_config / node_list).
    node_type is the class name ("NW_Node" / "NW_Sec_Device") so the dict can go through json.dumps.
    """
    nodes = []
    for node in sim.node_list:
        entry = {
            "node_type": type(node).__name__,
            "device_type": node.device_type,
            "device_ip": list(node.device_ip),
            "base_sec_level": node.base_sec_level,
            "security_level": node.security_level,
            "risk_level": node.risk_level,
        }
        if isinstance(node, NW_Sec_Device):
            entry["sec_modifier"] = node.sec_modifier
            entry["covered_devices"] = Simulation_Service.get_JSON_covered_devices(node.covered_devices)
        entry["connections"] = Simulation_Service.get_JSON_connections(node.connections)
        nodes.append(entry)
    return {"sim_id": sim.sim_id, "sim_config": sim.sim_config, "node_list": nodes}


def to_state_string(topology, sim_id=1):
    return build_simulation(topology, sim_id).get_sim_state()

def to_state_string_old(topology: dict[str, list[dict[str, Any]]], sim_id: str = "frontend") -> str:
    """Create the state string consumed by ``Simulation_Service``/``NW_Node``."""
    by_id = {node["id"]: node for node in topology["nodes"]}
    connections_by_source: dict[str, list[dict[str, Any]]] = {node["id"]: [] for node in topology["nodes"]}
    for edge in topology["edges"]:
        target = by_id[edge["target"]]
        connections_by_source[edge["source"]].append({
            "ip": target["device_ip"].split("."),
            "cost": edge["cost"],
            "bandwidth": edge["bandwidth"],
            "connection_type": edge["connection_type"],
            "source_port": edge["source_port"],
        })

    node_strings = []
    for node in topology["nodes"]:
        connections = []
        for connection in connections_by_source[node["id"]]:
            ip = ",".join(connection["ip"])
            connections.append(
                f"([{ip}],{connection['cost']},{connection['bandwidth']},"
                f"{connection['connection_type']},{connection['source_port']})"
            )
        node_ip = ",".join(node["device_ip"].split("."))
        node_strings.append(
            f"{node['device_type']},[{node_ip}],{node['base_sec_level']},"
            f"{node['base_sec_level']},{node['risk_level']},[{','.join(connections)}];"
        )
    return f"{sim_id},frontend,[{''.join(node_strings)}]"


def prepare_network(topology: dict[str, Any] | None, sim_id: str = "frontend") -> dict[str, Any]:
    normalized = normalize_topology(topology)
    sim = build_simulation(normalized, sim_id)
    return {"topology": normalized, "state_string": sim.get_sim_state(), "state_json": sim_to_json(sim)}
