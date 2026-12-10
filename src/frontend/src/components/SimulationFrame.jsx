import { useEffect, useRef, useMemo } from "react";
import cytoscape from "cytoscape";
import { STYLE } from "../graph/canvasStyle";
import { deserializeNetwork } from "../graph/networkSerializer";
import { resultToElements } from "../graph/resultAdapter";
import { formatChange, getOptimizationSummary } from "../graph/optimizationSummary";
import { SECURITY_ICON_URL } from "../deviceIcons";
import "./SimulationFrame.css";

// Security devices: teal
const SECURITY_COLOR = "#0F766E";

// Name, IP, and the solved level when a result is drawn
function frameLabel(node) {
  const lines = [node.data("label"), node.data("device_ip")];
  const level = node.data("level");
  if (level !== undefined) {
    lines.push(`Level: ${level}`);
  }
  return lines.join("\n");
}

// Editor style and frame-only rules
const FRAME_STYLE = [
  ...STYLE,
  {
    selector: "node",
    style: {
      label: frameLabel,
      "text-wrap": "wrap",
    },
  },
  { // Security Device: octagon, shield icon, teal
    selector: "node.security-device",
    style: {
      shape: "octagon",
      "background-color": SECURITY_COLOR,
      "background-image": SECURITY_ICON_URL,
    },
  },
  { // Secured Edge: teal outline
    selector: "edge.secured-link",
    style: {
      "line-outline-width": 1,
      "line-outline-color": SECURITY_COLOR,
      "target-arrow-color": SECURITY_COLOR,
    },
  },
  { selector: "core", style: { "active-bg-opacity": 0 } },
  { selector: ":active", style: { "overlay-opacity": 0 } },
];

function fitToFrame(cy) {
  cy.layout({ name: "preset", fit: true, padding: 5 }).run();
  if (cy.zoom() > 1) {
    cy.zoom(1);
    cy.center();
  }
}

// Read-only view of one simulation run's network
export default function SimulationFrame({ run }) {
  const containerRef = useRef(null);
  const cyRef = useRef(null);

  // Create the graph once when the frame appears, destroy it when the frame goes away
  useEffect(() => {
    const cy = cytoscape({
      container: containerRef.current,
      style: FRAME_STYLE,
      minZoom: 0.2,
      maxZoom: 4,
      autoungrabify: true,        // nodes can't be dragged
      autounselectify: true,      // nothing can be selected
      boxSelectionEnabled: false, // no box selection
    });
    cy.on("resize", () => fitToFrame(cy));
    cyRef.current = cy;
    return () => cy.destroy();
  }, []);

  const snapshot = run?.snapshot;
  const result = run?.result;

  // Draw the sent result on the network
  const drawing = useMemo(() => {
    if (result) {
      return resultToElements(result, snapshot);
    }
    return { elements: deserializeNetwork(snapshot), warnings: [] };
  }, [result, snapshot]);

  // Draw the run's network whenever a new drawing arrives
  useEffect(() => {
    const cy = cyRef.current;
    cy.elements().remove();
    cy.add(drawing.elements);
    fitToFrame(cy);
  }, [drawing]);

  // Start time
  const startTime = run ? new Date(run.startedAt).toLocaleTimeString() : "";

  // Solver status and total gap for classical runs with a placement
  const summary = getOptimizationSummary(run);

  return (
    <section className="simulation-frame" aria-label="Last simulation run">
      {run && (
        <div
          className={`simulation-frame__status simulation-frame__status--${run.status}`}
          role="status"
        >
          <span className="simulation-frame__solver">{run.solver ?? "Network check"}</span>
          {` · ${startTime} · ${run.status}`}
          {run.status === "failed" && ` — ${run.message}`}
          {summary && ` · ${summary.status} · gap ${formatChange(summary.gapBefore, summary.gapAfter)}`}
        </div>
      )}
      {drawing.warnings.length > 0 && (
        <ul className="simulation-frame__warnings" aria-label="Result warnings">
          {drawing.warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      )}
      <div className="simulation-frame__canvas">
        <div ref={containerRef} className="simulation-frame__graph" />
        {!run && (
          <div className="simulation-frame__empty">
            No run yet. Click Check network or Run to see the network here.
          </div>
        )}
      </div>
    </section>
  );
}
