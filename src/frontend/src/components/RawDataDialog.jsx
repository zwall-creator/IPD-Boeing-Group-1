import { useEffect, useRef } from "react";
import "./RawDataDialog.css";

/**
 * Raw Data Dialog: popup showing a run's raw data side by side:
 * the network the API accepted and the solver result
 */
export default function RawDataDialog({
  open,
  networkText,
  resultText,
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
      className="raw-data-dialog"
      onCancel={onClose}
      aria-labelledby="raw-data-title"
    >
      <h2 id="raw-data-title" className="raw-data-dialog__title">Raw run data</h2>
      <div className="raw-data-dialog__columns">
        <section>
          <h3>Network sent</h3>
          <pre>{networkText || "No network sent yet"}</pre>
        </section>
        <section>
          <h3>Solver result</h3>
          <pre>{resultText || "No result yet"}</pre>
        </section>
      </div>
      <button type="button" className="btn-secondary" onClick={onClose}>
        Close
      </button>
    </dialog>
  );
}
