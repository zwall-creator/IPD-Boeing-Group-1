# Classical solver result: backend → frontend

This doc covers where the classical (CP-SAT) result is produced, how it reaches the browser, and where to hook in to display it. Line numbers are from the `classical-solver` branch as of Dec 1 and may drift.

## TL;DR

- The result does **not** come back in the HTTP response to `POST /simulation/run`. That response only says "accepted". The solver runs in a background thread.
- The result arrives as a **server-sent event** (`simulation.done`) on `GET /events/stream`.
- In `App.jsx`, all events are in the `events` array from `useEventSource()`. The latest result is already pulled out as `resultStateJson` (around line 185).
- `resultStateJson` is the network **after** placement, in the JSON state format from `Simulation_Service.state_str_to_JSON`. Build your display from that.

## Flow

```
App.jsx  handleRunSimulation()
   │  runSim(...)  → POST /simulation/run   { solver, topology, ...weights, user_id, scenario_id }
   ▼
app.py  run_simulation()                   (line ~166)
   │  prepare_network(topology)            → normalized topology + input state_string / state_json
   │  build_simulation(topology)           → Simulation_Service `sim`
   │  starts thread _run_classical()       (line ~389)
   │  returns immediately: { ok, solver, params, topology, state_string, state_json, scenario_id }
   ▼
_run_classical()                           (line ~209)
   │  _broadcast("simulation.started", ...)
   │  _broadcast("simulation.progress", ...) ×5
   │  result = run_classical(sim, sample_devices())   → classical/classical_backend.py
   │  _broadcast("simulation.done", { solver, status, params, run_id, **result })   (line ~246)
   ▼
_broadcast()  → every open /events/stream connection    (app.py line ~54)
   ▼
useEventSource.js  es.onmessage             (line ~83)
   │  JSON.parse(e.data) → setEvents(prev => [...prev, event])
   ▼
App.jsx  events  → resultStateJson          (line ~185)
   ▼
rendered in the Simulation Runs view        (line ~498, currently a raw <pre>)
```

## Where the result is built (backend)

**`src/computation/classical/classical_backend.py`**

| Function | What it does |
|---|---|
| `run_classical(sim, sec_devices)` | Entry point. Flattens the network, runs CP-SAT (`exec_classical`), builds the result network, returns the payload. Raises if there's no placement. |
| `solver_output_to_network(...)` | Builds a **new** `Simulation_Service` with copies of the original nodes (with solved `security_level`), plus the placed `NW_Sec_Device`s with `covered_devices` filled in. |
| `build_api_response(new_sim, result)` | Builds the dict that ends up in the event (see below). |

**`src/computation/network_adapter.py`**: `sim_to_json(sim)` turns a `Simulation_Service` into the JSON state format. It's used for both the input network and the result.

## The `simulation.done` event

Every SSE message looks like `{ "type": ..., "data": {...}, "timestamp": ... }`. For a successful classical run, `data` is:

```jsonc
{
  "solver": "classical",
  "status": "success",            // "error" on failure (then there's an "error" string and no result fields)
  "params": { "securityWeight": 50, "costWeight": 50, "bandwidthWeight": 50, "riskThreshold": 30 },
  "run_id": 1,

  // from build_api_response / run_classical:
  "solver_status": "OPTIMAL",     // CP-SAT status name
  "objective": 12,                // solver objective value (int)
  "state": "1#None#[PC%[10&0&0&1]%...]",   // result network, delimiter-format state string
  "state_json": { ... },          // result network, JSON format (see below)  ← use this
  "placement": {                  // security device → the link it was placed on
    "192.0.2.1": ["10.0.0.1", "10.0.0.2"]
  },
  "levels": {                     // solved security level per original node
    "10.0.0.1": 4.5,
    "10.0.0.2": 2.0
  }
}
```

### `state_json` format

This is the same shape as `Simulation_Service.state_str_to_JSON`, except `node_type` is a class-name string instead of the Python class.

```jsonc
{
  "sim_id": 1,
  "sim_config": null,
  "node_list": [
    {
      "node_type": "NW_Node",
      "device_type": "PC",
      "device_ip": [10, 0, 0, 1],
      "base_sec_level": 3.0,
      "security_level": 4.5,       // after placement
      "risk_level": 5.0,
      "connections": [
        { "destination_ip": [10, 0, 0, 2], "cost": 1, "bandwidth": 10,
          "connection_type": "TCP", "source_port": 80 }
      ]
    },
    {
      "node_type": "NW_Sec_Device",     // a placed security device
      "device_type": "Router",
      "device_ip": [192, 0, 2, 1],
      "base_sec_level": 0.0,
      "security_level": 0.0,
      "risk_level": 0.0,
      "sec_modifier": 1.5,
      "covered_devices": [ { "covered_ip": [10, 0, 0, 1] } ],
      "connections": []
    }
  ]
}
```

Notes for the display:
- Placed devices are the `NW_Sec_Device` entries. Use `placement[device_ip]` for the link each one sits on. Use `covered_devices` for the nodes it protects.
- Original nodes keep the same IPs as the input. Compare `security_level` (after) with `base_sec_level` (before) and `risk_level` (target).
- The canvas works with node **ids**, but the result uses **IPs**. `topology.nodes[i].device_ip` maps between them. The normalized topology is in the `/simulation/run` response and in the `simulation.started` event.
- Security devices come from `sample_devices()` for now (TODO: take them from the request). The `192.0.2.x` IPs aren't on the canvas.

## Where it's received (frontend)

**`src/frontend/src/hooks/useEventSource.js`**
- Opens `new EventSource(BACKEND_URL + '/events/stream')` (around line 74).
- `onmessage` parses each frame and appends it to `events` (around line 83).
- Also exports `runSim` and `prepareNetwork` (the POST helpers).

**`src/frontend/src/App.jsx`**
- Around line 102: `const { events, ... } = useEventSource();`
- Around line 185:
  ```js
  const resultStateJson = [...events].reverse()
    .find(ev => ev.type === 'simulation.done' && ev.data?.state_json)?.data.state_json;
  const resultState = resultStateJson ? JSON.stringify(resultStateJson, null, 2) : '';
  ```
  To get the rest of the result (`placement`, `levels`, `objective`), grab the whole event in place of just `.data.state_json`:
  ```js
  const lastDone = [...events].reverse().find(ev => ev.type === 'simulation.done' && ev.data?.solver === 'classical');
  const result = lastDone?.data;   // result.state_json, result.placement, result.levels, ...
  ```
- Around line 498: the current display, a raw `<pre>` of `resultState` in the Simulation Runs view. Swap this out for your component, e.g. `<ResultView result={result} topology={...} />`.
- `getRunStatus()` (line ~42) and `<SimulationFrame run={liveRun} />` (line ~505) handle the live status/progress box. You don't need to touch them for the result itself.

**Input network (before solving):** `preparedState` is the pretty-printed `state_json` from the `/simulation/prepare` or `/simulation/run` response. It's set in `handlePrepareNetwork` and `handleRunSimulation`.

## Gotchas

- `clearLogs()` / Reset canvas calls `clearEvents()`. That wipes `events`, so the result disappears too. Copy the result into its own state if it should survive a reset.
- On failure, `simulation.done` has `status: "error"` plus `error`, and an `error` event comes first. There's no `state_json`, so guard for it.
- Quantum runs also send `simulation.done`, with different fields (`placement` is a bit list, no `state_json`). Filter on `ev.data.solver === 'classical'`.
- The event isn't stored per run in the DB yet (`run_id` is a placeholder `1` for classical). Saved-run history won't have classical results until that's wired up.
