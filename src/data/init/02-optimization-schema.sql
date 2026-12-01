-- Compatibility step for databases created with the former integer-ID
-- optimization schema. It runs before 02_simulation_schema.sql so the new
-- UUID-based tables can be created without foreign-key type conflicts.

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
  END IF;
END;
$$;
