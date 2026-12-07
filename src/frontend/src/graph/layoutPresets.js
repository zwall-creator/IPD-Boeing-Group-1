/**
 * Starter network templates for the canvas
 * Shared by NetworkCanvas and GraphToolsPanel
 * Each node is [deviceType, label, x, y], optionally followed by securityLevel, riskLevel
 * Each edge is [sourceNodeIndex, targetNodeIndex]
 */
export const LAYOUT_PRESETS = {
  lan: {
    label: 'Office LAN',
    nodes: [
      ['Router', 'Gateway', 220, 190, 2, 3.5],
      ['Switch', 'Core Switch', 430, 190, 2, 3],
      ['PC', 'Workstation 1', 650, 110, 1, 2],
      ['PC', 'Workstation 2', 650, 270, 1, 2],
      ['Server', 'File Server', 430, 360, 1, 6],
    ],
    edges: [[0, 1], [1, 2], [1, 3], [1, 4]],
  },
  dmz: {
    label: 'DMZ',
    nodes: [
      ['Router', 'Internet Router', 150, 210, 3, 4.5],
      ['Switch', 'DMZ Switch', 360, 210, 2, 3],
      ['Server', 'Web Server', 600, 120, 1, 8],
      ['Server', 'Mail Server', 600, 300, 2, 3],
    ],
    edges: [[0, 1], [1, 2], [1, 3]],
  },
  wan: {
    label: 'Branch WAN',
    nodes: [
      ['Router', 'HQ Router', 180, 220, 2, 5],
      ['Router', 'Branch Router', 520, 120, 1, 4],
      ['Router', 'Remote Router', 520, 320, 1, 2],
      ['Switch', 'HQ Switch', 820, 220, 2, 3],
      ['Server', 'Application Server', 1030, 220, 1, 8],
    ],
    edges: [[0, 1], [0, 2], [0, 3], [3, 4]],
  },
};