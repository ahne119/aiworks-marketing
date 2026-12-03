-- Optional: enable Supabase Cron (pg_cron) in Dashboard first; run as postgres.
-- No API keys or paid service needed. Every 15 minutes, max 100 due rows per run.
select cron.schedule('aiworks-v22-prepare','*/15 * * * *','select public.prepare_due_v22();');
