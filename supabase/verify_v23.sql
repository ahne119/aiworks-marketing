select jobid,jobname,schedule,command,active from cron.job where jobname='aiworks-v22-prepare';
select jobid,status,return_message,start_time,end_time from cron.job_run_details where jobid in(select jobid from cron.job where jobname='aiworks-v22-prepare') order by start_time desc limit 10;
select state,count(*) from public.auto_draft_runs group by state;
