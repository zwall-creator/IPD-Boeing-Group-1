-- Preserve databases created with the former integer-ID optimization schema.
-- New persistence uses the UUID-based simulation schema from
-- 02_simulation_schema.sql. This migration only runs when the old columns are
-- detected and keeps the old tables under legacy_* names for inspection.

DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'simulation_runs'
      AND column_name = 'security_weight'
  ) THEN
    ALTER TABLE public.simulation_runs RENAME TO legacy_simulation_runs;
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'simulation_results') THEN
      ALTER TABLE public.simulation_results RENAME TO legacy_simulation_results;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'network_snapshots') THEN
      ALTER TABLE public.network_snapshots RENAME TO legacy_network_snapshots;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'simulation_logs') THEN
      ALTER TABLE public.simulation_logs RENAME TO legacy_simulation_logs;
    END IF;

    CREATE TABLE public.simulation_runs (
      id uuid primary key default gen_random_uuid(),
      scenario_id uuid not null references public.scenarios(id) on delete cascade,
      solver text not null check (solver in ('classical', 'quantum')),
      status text not null default 'queued'
        check (status in ('queued', 'running', 'completed', 'failed')),
      started_at timestamptz,
      completed_at timestamptz,
      result jsonb,
      created_at timestamptz not null default now()
    );
    CREATE INDEX IF NOT EXISTS simulation_runs_created_at_idx ON public.simulation_runs (created_at desc);
    CREATE INDEX IF NOT EXISTS simulation_runs_scenario_id_idx ON public.simulation_runs (scenario_id);
  END IF;
END;
$$;

CREATE INDEX IF NOT EXISTS simulation_runs_scenario_id_idx ON public.simulation_runs (scenario_id);
CREATE INDEX IF NOT EXISTS simulation_runs_created_at_idx ON public.simulation_runs (created_at DESC);
CREATE INDEX IF NOT EXISTS logs_simulation_run_id_idx ON public.logs (simulation_run_id, created_at);
CREATE INDEX IF NOT EXISTS solutions_report_id_idx ON public.solutions (report_id);
