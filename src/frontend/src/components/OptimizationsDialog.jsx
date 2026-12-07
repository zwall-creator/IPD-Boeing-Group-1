import { useEffect, useRef } from "react";
import { formatChange, formatNumber, formatStrength } from "../graph/optimizationSummary";
import "./OptimizationsDialog.css";

/**
 * Optimizations Dialog: popup showing what a classical run changed:
 * devices placed and each node's security level and gap before -> after
 */
export default function OptimizationsDialog({
  open,
  summary,
  message,
  onClose,
}) {
  const dialogRef = useRef(null);

  // Open or close the dialog
  useEffect(() => {
    const dialog = dialogRef.current;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      className="optimizations-dialog"
      onCancel={onClose}
      aria-labelledby="optimizations-title"
    >
      <h2 id="optimizations-title" className="optimizations-dialog__title">Optimizations</h2>
      {summary ? (
        <div className="optimizations-dialog__body">
          <section>
            <h3>Summary</h3>
            <table>
              <tbody>
                <tr>
                  <th scope="row">Solver status</th>
                  <td>{summary.status}</td>
                </tr>
                <tr>
                  <th scope="row">Total security gap</th>
                  <td>{formatChange(summary.gapBefore, summary.gapAfter)}</td>
                </tr>
              </tbody>
            </table>
          </section>
          <section>
            <h3>Devices placed</h3>
            <table>
              <thead>
                <tr>
                  <th scope="col">Device</th>
                  <th scope="col">Strength</th>
                  <th scope="col">Link</th>
                </tr>
              </thead>
              <tbody>
                {summary.devices.map((device) => (
                  <tr key={device.ip}>
                    <td>{device.ip}</td>
                    <td>{formatStrength(device.strength)}</td>
                    <td>{device.link.join(" ↔ ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <section>
            <h3>Node changes</h3>
            <table>
              <thead>
                <tr>
                  <th scope="col">Node</th>
                  <th scope="col">Risk</th>
                  <th scope="col">Security level</th>
                  <th scope="col">Gap</th>
                </tr>
              </thead>
              <tbody>
                {summary.nodes.map((node, index) => (
                  <tr key={`${node.ip}-${index}`}>
                    <td>{node.name}</td>
                    <td>{formatNumber(node.risk)}</td>
                    <td>{formatChange(node.levelBefore, node.levelAfter)}</td>
                    <td>{formatChange(node.gapBefore, node.gapAfter)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <p className="optimizations-dialog__note">Gap = max(0, risk - security level); lower is better.</p>
        </div>
      ) : (
        <p>{message}</p>
      )}
      <button type="button" className="btn-secondary" onClick={onClose}>
        Close
      </button>
    </dialog>
  );
}
