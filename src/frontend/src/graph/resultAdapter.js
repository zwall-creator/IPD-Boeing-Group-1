/**
 * Reads solver results for the simulation frame
 */

import { deserializeNetwork } from "./networkSerializer";

const UNSUPPORTED = "This result format can't be drawn yet";

// Turn a solver result into { devices, levels }, or {error} if the result is unsupported
export function readResult(result) {
  const placement = result?.placement;
  const levels = result?.levels;

  // Missing fields, or placement as a 0/1 array (quantum): can't draw it
  if (!placement || !levels || Array.isArray(placement)) {
    return { error: UNSUPPORTED };
  }

  // Every device sits on link [ipA, ipB]
  const links = Object.values(placement);
  if (!links.every((link) => Array.isArray(link) && link.length === 2)) {
    return { error: UNSUPPORTED };
  }

  const devices = Object.entries(placement).map(([id, link]) => ({
    id,
    type: null,
    link,
  }));

  return { devices, levels };
}

// Map each IP to the corresponding canvas node id, if shared by multiple nodes give a warning
function buildIpMap(nodes, warnings) {
  const ipToId = new Map();
  const duplicates = new Set(); // list without repeats

  for (const node of nodes) {
    if (ipToId.has(node.device_ip)) {
      duplicates.add(node.device_ip);
    } else {
      ipToId.set(node.device_ip, node.id);
    }
  }

  // Remove duplicates
  for (const ip of duplicates) {
    ipToId.delete(ip);
    warnings.push(`Two or more devices share IP ${ip}, so the results for that IP can't be drawn`);
  }
  
  return ipToId;
}

// Put one security device on its link (sub-step 5b), or warn if the link isn't in the network
function placeDevice(elements, device, ipToId, warnings) {
  const [ipA, ipB] = device.link;
  const a = ipToId.get(ipA);
  const b = ipToId.get(ipB);

  // Devices are "both" for now, all possible edges between the given nodes will be used
  const linkEdges = elements.filter(
    (el) =>
      el.group === "edges" &&
      ((el.data.source === a && el.data.target === b) ||
        (el.data.source === b && el.data.target === a))
  );

  if (linkEdges.length === 0) {
    warnings.push(`Security device ${device.id} is on link ${ipA} - ${ipB}, which doesn't match any connection in the network`);
    return;
  }

  const posA = elements.find((el) => el.data.id === a).position;
  const posB = elements.find((el) => el.data.id === b).position;
  const secId = `sec-${device.id}`;
  elements.push({
    group: "nodes",
    data: { id: secId, label: "Security Device", device_ip: device.id, device_type: device.type },
    position: { x: (posA.x + posB.x) / 2, y: (posA.y + posB.y) / 2 },
    classes: "security-device",
  });

  // Split each edge in two through the security device: source -> security device -> target
  for (const edge of linkEdges) {
    elements.splice(elements.indexOf(edge), 1); // remove the original edge
    elements.push(
      { group: "edges", data: { ...edge.data, id: `${edge.data.id}-in`, target: secId }, classes: "secured-link" },
      { group: "edges", data: { ...edge.data, id: `${edge.data.id}-out`, source: secId }, classes: "secured-link" },
    );
  }
}

// Copy each solved level onto its node's data
function applyLevels(elements, levels, ipToId, warnings) {
  for (const [ip, level] of Object.entries(levels)) {
    const id = ipToId.get(ip);
    const node = elements.find((el) => el.data.id === id);
    if (!node) {
      warnings.push(`Level for ${ip} isn't shown: no single device in the network has that IP`);
      continue; // skip to next IP
    }
    node.data.level = level;
  }
}

/**
 * Draw a result on top of the sent network
 * Returns: { elements, warnings } - problems give warnings but not errors
 */
export function resultToElements(result, sentTopology) {
  const elements = deserializeNetwork(sentTopology);
  const warnings = [];

  const read = readResult(result);
  if (read.error) {
    warnings.push(read.error);
    return { elements, warnings }; // sent network + warnings for why we can't draw the result
  }

  const ipToId = buildIpMap(sentTopology?.nodes ?? [], warnings);

  for (const device of read.devices) {
    placeDevice(elements, device, ipToId, warnings);
  }

  applyLevels(elements, read.levels, ipToId, warnings);

  return { elements, warnings };
}
