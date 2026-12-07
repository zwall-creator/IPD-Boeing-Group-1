/**
 * Summarizes what a classical run changed, for the View Optimizations dialog
 */

import { readResult } from "./resultAdapter";

// Solver statuses whose placement is worth showing
const SHOWN_STATUSES = ["OPTIMAL", "FEASIBLE"];

// Gap = max(0, risk - security level), lower is better
function gap(risk, level) {
  return Math.max(0, risk - level);
}

// [10, 0, 0, 1] -> "10.0.0.1"
function ipString(ip) {
  return Array.isArray(ip) ? ip.join(".") : String(ip);
}

// Map each IP in the sent network to its node name
// Unnamed nodes (label falls back to the id) and IPs shared by multiple nodes get no name
function buildNameMap(snapshot) {
  const names = new Map();
  const duplicates = new Set();

  for (const node of snapshot?.nodes ?? []) {
    if (names.has(node.device_ip)) {
      duplicates.add(node.device_ip);
    } else if (node.label && node.label !== node.id) {
      names.set(node.device_ip, node.label);
    }
  }

  for (const ip of duplicates) {
    names.delete(ip);
  }

  return names;
}

/**
 * Summarize a run: devices placed, and each network node's level and gap before -> after
 * Returns: { status, gapBefore, gapAfter, devices, nodes }, or null if there's nothing to show
 * (not classical, not complete, not OPTIMAL/FEASIBLE, or missing data)
 */
export function getOptimizationSummary(run) {
  const result = run?.result;
  if (
    run?.status !== "complete" ||
    result?.solver !== "classical" ||
    !SHOWN_STATUSES.includes(result.solver_status)
  ) {
    return null;
  }

  // Quantum (0/1 array) or malformed placement: nothing to show
  const read = readResult(result);
  const nodeList = result.state_json?.node_list;
  if (read.error || !Array.isArray(nodeList)) {
    return null;
  }

  const names = buildNameMap(run.snapshot);
  const nameOf = (ip) => names.get(ip) ?? ip;

  // One row per network node
  const nodes = nodeList
    .filter((node) => node.node_type === "NW_Node")
    .map((node) => {
      const ip = ipString(node.device_ip);
      return {
        ip,
        name: nameOf(ip),
        risk: node.risk_level,
        levelBefore: node.base_sec_level,
        levelAfter: node.security_level,
        gapBefore: gap(node.risk_level, node.base_sec_level),
        gapAfter: gap(node.risk_level, node.security_level),
      };
    });

  // Each placed device: strength from its node entry, link from the placement
  const strengths = new Map(
    nodeList
      .filter((node) => node.node_type === "NW_Sec_Device")
      .map((device) => [ipString(device.device_ip), device.sec_modifier])
  );
  const devices = read.devices.map((device) => ({
    ip: device.id,
    strength: strengths.get(device.id),
    link: device.link.map(nameOf),
  }));

  // Missing or non-numeric values: show nothing rather than wrong numbers
  const numbers = [
    ...nodes.flatMap((node) => [node.risk, node.levelBefore, node.levelAfter]),
    ...devices.map((device) => device.strength),
  ];
  if (!numbers.every(Number.isFinite)) {
    return null;
  }

  const total = (key) => nodes.reduce((sum, node) => sum + node[key], 0);

  return {
    status: result.solver_status,
    gapBefore: total("gapBefore"),
    gapAfter: total("gapAfter"),
    devices,
    nodes,
  };
}

// One line for the dialog when getOptimizationSummary(run) is null, saying why
export function getOptimizationsMessage(run) {
  if (!run || run.status === "checked") {
    return "Optimizations will be visible here once a simulation run has been completed.";
  }
  if (run.status === "starting" || run.status === "running") {
    return "The simulation is still running.";
  }
  if (run.status === "failed") {
    return `The last run failed: ${run.message}`;
  }
  // Quantum, or a result that can't be read
  return "This run's results can't be shown.";
}

// At most 2 decimals, no trailing zeros: 3.50 -> "3.5", 4.00 -> "4"
export function formatNumber(value) {
  return String(Number(value.toFixed(2)));
}

// "before → after"
export function formatChange(before, after) {
  return `${formatNumber(before)} → ${formatNumber(after)}`;
}

// Device strength with its sign: "+1.5"
export function formatStrength(value) {
  return value >= 0 ? `+${formatNumber(value)}` : formatNumber(value);
}
