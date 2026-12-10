"""Persistence helpers for simulation scenarios, runs, and history."""

import json
import logging
import math
import os
import uuid
from contextlib import contextmanager
from typing import Optional

log = logging.getLogger(__name__)
_pool = None


def _get_pool():
    """Lazily initialise a small PostgreSQL connection pool."""
    global _pool
    if _pool is not None:
        return _pool

    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        log.warning("DATABASE_URL not set - database persistence disabled")
        return None

    try:
        from psycopg2 import pool as pg_pool

        _pool = pg_pool.SimpleConnectionPool(1, 10, dsn=url)
        log.info("Database connection pool initialised")
        return _pool
    except Exception as exc:
        log.warning("Could not connect to database: %s - persistence disabled", exc)
        return None


@contextmanager
def get_conn():
    pool = _get_pool()
    if pool is None:
        yield None
        return

    conn = None
    try:
        conn = pool.getconn()
        yield conn
        conn.commit()
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            pool.putconn(conn)


def _json_value(value):
    """Return a JSON-safe copy for PostgreSQL JSONB columns."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def _uuid_or_none(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, AttributeError):
        return None


def ensure_scenario(
    user_id: str | None,
    topology: dict,
    scenario_id: str | None = None,
    name: str = "Current network",
) -> Optional[str]:
    """Create or update a scenario owned by the current user."""
    owner_id = _uuid_or_none(user_id)
    requested_id = _uuid_or_none(scenario_id)
    if owner_id is None:
        return None

    topology = _json_value(topology)
    try:
        with get_conn() as conn:
            if conn is None:
                return None
            with conn.cursor() as cur:
                if requested_id:
                    cur.execute(
                        """
                        UPDATE scenarios
                        SET name = %s, topology = %s::jsonb, updated_at = NOW()
                        WHERE id = %s AND created_by = %s
                        RETURNING id
                        """,
                        (name, json.dumps(topology), requested_id, owner_id),
                    )
                    row = cur.fetchone()
                    if row:
                        return str(row[0])

                cur.execute(
                    """
                    INSERT INTO scenarios (name, topology, created_by)
                    VALUES (%s, %s::jsonb, %s)
                    RETURNING id
                    """,
                    (name, json.dumps(topology), owner_id),
                )
                return str(cur.fetchone()[0])
    except Exception as exc:
        log.warning("ensure_scenario failed: %s", exc)
        return None


def insert_run(solver: str, opt_params: dict, scenario_id: str | None = None) -> Optional[str]:
    """Insert a running simulation row and return its UUID."""
    scenario_uuid = _uuid_or_none(scenario_id)
    if scenario_uuid is None:
        return None

    try:
        with get_conn() as conn:
            if conn is None:
                return None
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO simulation_runs (scenario_id, solver, status, started_at)
                    VALUES (%s, %s, 'running', NOW())
                    RETURNING id
                    """,
                    (scenario_uuid, solver),
                )
                return str(cur.fetchone()[0])
    except Exception as exc:
        log.warning("insert_run failed: %s", exc)
        return None


def insert_log(
    run_id: str | None,
    step: int,
    total: int,
    message: str,
    level: str = "info",
    event_type: str = "progress",
) -> None:
    """Persist a progress event in the simulation schema's logs table."""
    run_uuid = _uuid_or_none(run_id)
    if run_uuid is None:
        return
    try:
        with get_conn() as conn:
            if conn is None:
                return
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO logs (simulation_run_id, level, event_type, message, metadata)
                    VALUES (%s, %s, %s, %s, %s::jsonb)
                    """,
                    (run_uuid, level, event_type, message, json.dumps({"step": step, "total": total})),
                )
    except Exception as exc:
        log.warning("insert_log failed: %s", exc)


def complete_run(run_id: str | None, status: str, result: dict) -> None:
    """Store the final result, report, and solution for a completed run."""
    run_uuid = _uuid_or_none(run_id)
    if run_uuid is None:
        return
    stored_status = "failed" if status in {"error", "invalid"} else "completed"
    safe_result = _json_value(result)
    summary = safe_result.get("summary") or f"{safe_result.get('solver', 'Simulation')} run {stored_status}."
    metrics = safe_result.get("metrics", {})
    try:
        with get_conn() as conn:
            if conn is None:
                return
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE simulation_runs
                    SET status = %s, completed_at = NOW(), result = %s::jsonb
                    WHERE id = %s
                    """,
                    (stored_status, json.dumps(safe_result), run_uuid),
                )
                cur.execute(
                    """
                    INSERT INTO reports (simulation_run_id, title, summary, metrics)
                    VALUES (%s, %s, %s, %s::jsonb)
                    ON CONFLICT (simulation_run_id) DO UPDATE
                    SET title = EXCLUDED.title, summary = EXCLUDED.summary, metrics = EXCLUDED.metrics
                    RETURNING id
                    """,
                    (
                        run_uuid,
                        f"{safe_result.get('solver', 'Simulation').title()} simulation report",
                        summary,
                        json.dumps(metrics),
                    ),
                )
                report_id = cur.fetchone()[0]
                cur.execute(
                    """
                    INSERT INTO solutions (report_id, name, description, payload, selected)
                    VALUES (%s, %s, %s, %s::jsonb, TRUE)
                    """,
                    (
                        report_id,
                        "Solver result",
                        "Stored solver output for this simulation run.",
                        json.dumps(safe_result),
                    ),
                )
    except Exception as exc:
        log.warning("complete_run failed: %s", exc)


def get_runs(user_id: str | None, scenario_id: str | None = None, limit: int = 20) -> list:
    """Return recent runs belonging to a user, optionally filtered by scenario."""
    owner_id = _uuid_or_none(user_id)
    if owner_id is None:
        return []
    scenario_uuid = _uuid_or_none(scenario_id)
    try:
        with get_conn() as conn:
            if conn is None:
                return []
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT r.id, r.scenario_id, s.name AS scenario_name,
                           r.solver, r.status, r.started_at, r.completed_at,
                           r.result, rep.id AS report_id, rep.title AS report_title,
                           rep.summary AS report_summary, rep.metrics
                    FROM simulation_runs r
                    JOIN scenarios s ON s.id = r.scenario_id
                    LEFT JOIN reports rep ON rep.simulation_run_id = r.id
                    WHERE s.created_by = %s
                      AND (%s IS NULL OR r.scenario_id = %s)
                    ORDER BY r.created_at DESC
                    LIMIT %s
                    """,
                    (owner_id, scenario_uuid, scenario_uuid, max(1, min(int(limit), 100))),
                )
                columns = [description[0] for description in cur.description]
                return [dict(zip(columns, row)) for row in cur.fetchall()]
    except Exception as exc:
        log.warning("get_runs failed: %s", exc)
        return []
