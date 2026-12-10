# Running the Tests

All tests run inside the Docker containers, so you don't need Python or Node installed locally. Run every command from the repo root (the folder containing `docker-compose.yml`).

Start the stack first:

```bash
docker compose up -d
```

| Container | Runs | How |
|---|---|---|
| `computation` | computation + classical tests | `docker compose exec` (already running) |
| `simulation` | simulation + IOStream tests | `docker compose run --rm` (on-demand, `tools` profile; `--build` keeps the image current) |
| `frontend` | lint | `docker compose exec` |

## Quick reference

| Test | Area | Framework | Status (Dec 2026) |
|---|---|---|---|
| `src/computation/test_network_adapter.py` | Cytoscape → state string | unittest | ✅ |
| `src/computation/test_api_validation.py` | `/simulation/prepare` input validation | unittest | ✅ |
| `src/computation/tests/test_reports.py` | Report service + PDF | **pytest** | ✅ |
| `src/computation/tests/test_quantum_algorithms.py` | QAOA vs classical, validator | unittest | ✅ |
| `src/computation/verify_qiskit.py` | Qiskit install check (Bell state) | script | ✅ |
| `src/computation/classical/solver_test.py` | CP-SAT vs brute force on toy networks | script | ✅ |
| `src/simulation/testers/Simulation_Service_Test.py` | Simulation service | unittest | ✅ 23/23 |
| `src/simulation/testers/NW_Structure_Test.py` | Nodes / security devices | unittest | ⚠️ 28/32, see below |
| `src/data/IO/Testers/IOStream_Test.py` | File I/O streams | unittest | ✅ 61/61 |
| Frontend | lint only (no unit tests) | oxlint | — |

## Computation (`computation` container)

```bash
# unittest suites
docker compose exec computation python -m unittest test_network_adapter test_api_validation tests.test_quantum_algorithms -v

# report tests (pytest isn't in requirements.txt, so install it first; it's lost when the image is rebuilt)
docker compose exec computation sh -c "pip install -q pytest && python -m pytest tests/test_reports.py -v"

# Qiskit sanity check
docker compose exec computation python verify_qiskit.py
```

### Classical solver check (`classical/solver_test.py`)

This script runs six hand-calculated toy networks through both the CP-SAT solver and the brute-force solver. It prints `PASS`/`FAIL` for each one and ends with `all tests passed`.

```bash
docker compose exec computation python -m classical.solver_test
```

Run it with `-m` from `/app` as shown above. Running `python classical/solver_test.py` directly breaks the package-relative imports.

`classical/test_import.py` is an old import scratch file, not a test.

## Simulation (`simulation` container)

These tests import `src.simulation...`, so the commands mount the repo's `src/` folder into the container at `/repo/src` and run from `/repo`. The `--rm` flag removes the container when the tests finish.

```bash
docker compose run --rm --build -v "$PWD/src:/repo/src" -w /repo simulation \
  python -m unittest src.simulation.testers.NW_Structure_Test src.simulation.testers.Simulation_Service_Test -v
```

**Known failures:** 4 `NW_Sec_Device` tests in `NW_Structure_Test` error with `device_type must be an approved type`. The tests use device types that `NW_Structure.py` no longer accepts.

## Data / IOStream (`simulation` container)

No container includes `src/data`, so this suite reuses the `simulation` image (plain Python 3.12, no extra dependencies) with `src/` mounted the same way:

```bash
docker compose run --rm --build -v "$PWD/src:/repo/src" -w /repo simulation \
  python -m unittest src.data.IO.Testers.IOStream_Test -v
```

- The tests write into `src/data/IO/Testers/test-files/` through the mount, so check `git status` afterwards.
- Leave `system = "Mac"` at the top of the file as it is. The container is Linux, which uses the same `/` paths, even when the host is Windows.
## Frontend (`frontend` container)

There are no unit tests. Run the linter:

```bash
docker compose exec frontend npm run lint
```

For the manual sign-in check (Supabase account creation and profile row), see `src/data/README.md`.

> **Windows:** `$PWD` works in PowerShell and Git Bash. In cmd, use `%cd%` instead.
