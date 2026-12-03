-- Rollback-only integration test. Run as postgres AFTER upgrade, BEFORE enabling V2.3 cron.
-- The function may process other due rows in this transaction; all effects are rolled back.
begin;
do $$
declare u uuid; b uuid; s uuid; p uuid; n integer; txt text;
begin
 select id into u from auth.users where email_confirmed_at is not null order by id limit 1;
 if u is null then raise exception 'Confirmed account required'; end if;
 if public.aw_encode_v23('한 글&') <> '%ED%95%9C%20%EA%B8%80%26' then raise exception 'UTF8 encoding failed'; end if;
 foreach txt in array array['YouTube Shorts','Instagram Reels','TikTok','네이버 블로그'] loop
  if strpos(public.aw_draft_v23('TEST','https://example.com/?lang=ko#top','설명','대상',txt,'한 글','목표',gen_random_uuid()),'utm_source=')=0 then raise exception 'Missing link: %',txt; end if;
 end loop;
 insert into public.brands(owner_id,name,website) values(u,'V23 TEST '||gen_random_uuid(),'https://example.com/') returning id into b;
 insert into public.marketing_strategies(owner_id,brand_id,goal,topics,auto_prepare) values(u,b,'test',array['test'],true);
 insert into public.content_schedule(owner_id,brand_id,channel,topic,scheduled_date,scheduled_time) values(u,b,'YouTube Shorts','test',date '2000-01-01','00:00') returning id into s;
 perform public.generate_due_v23();
 select plan_id into p from public.auto_draft_runs where schedule_id=s and state='created';
 if p is null then raise exception 'Draft not generated (check due backlog or job lock)'; end if;
 if not exists(select 1 from public.plans where id=p and owner_id=u and status='검토 대기') then raise exception 'Plan mismatch'; end if;
 perform public.generate_due_v23();
 select count(*) into n from public.plans where brand_id=b;
 if n<>1 then raise exception 'Duplicate plan'; end if;
 if has_function_privilege('authenticated','public.generate_due_v23()','EXECUTE') or has_function_privilege('anon','public.generate_due_v23()','EXECUTE') then raise exception 'Unexpected function access'; end if;
 if has_table_privilege('authenticated','public.auto_draft_runs','INSERT') then raise exception 'Unexpected log write'; end if;
end $$;
rollback;
select 'PASS: draft, UTM, duplicate protection, basic grants; all test writes rolled back' as result;
