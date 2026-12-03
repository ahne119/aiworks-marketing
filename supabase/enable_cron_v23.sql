-- Reuse the existing named job, avoiding parallel V2.2 and V2.3 jobs.
select cron.schedule('aiworks-v22-prepare','*/15 * * * *','select public.generate_due_v23();');
